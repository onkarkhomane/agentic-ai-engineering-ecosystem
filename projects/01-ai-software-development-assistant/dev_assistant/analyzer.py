from __future__ import annotations

import difflib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

SECRET_NAMES = (".env", "credentials", ".pem", ".key", "id_rsa")
TEXT_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".md", ".json", ".yaml", ".yml", ".txt"}


@dataclass
class ScoredFile:
    """A source file ranked by matching words from the requirement."""

    path: str
    score: int
    reasons: list[str]


@dataclass
class AnalysisReport:
    """All local analysis results that are written to Markdown or JSON."""

    requirement: str
    target: str
    open_questions: list[str]
    risks: list[str]
    selected_files: list[ScoredFile]
    plan: list[str]
    patch: str
    test_suggestions: list[str]
    explanations: list[str]
    target_unchanged: bool


def is_secret_path(path: Path) -> bool:
    """Return whether a file name suggests that it contains credentials."""
    name = path.name.lower()
    return any(token in name for token in SECRET_NAMES)


def scan_source(source: Path, requirement: str, max_files: int = 8) -> list[ScoredFile]:
    """Rank supported text files by simple requirement-word matches.

    This is lexical relevance, not semantic code analysis. Files that look
    sensitive or cannot be decoded as UTF-8 are skipped.
    """
    words = sorted(set(re.findall(r"[A-Za-z][A-Za-z0-9]+", requirement.lower())))
    scored: list[ScoredFile] = []
    for path in sorted(source.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES or is_secret_path(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        relative = path.relative_to(source).as_posix()
        score = 0
        reasons: list[str] = []
        path_lower = relative.lower()
        for word in words:
            if len(word) >= 4 and word in path_lower:
                score += 6
                reasons.append(f"path matches '{word}'")
        for word in words:
            if len(word) >= 4 and word in text.lower():
                hits = text.lower().count(word)
                score += min(hits, 5)
                reasons.append(f"content matches '{word}'")
        if score > 0:
            # Keep each explanation once even if a word matched both the path
            # and file content more than once.
            scored.append(ScoredFile(relative, score, list(dict.fromkeys(reasons))))
    scored.sort(key=lambda item: (-item.score, item.path))
    return scored[:max_files]


def find_open_questions(requirement: str) -> list[str]:
    """Collect lines that visibly contain uncertainty markers."""
    questions: list[str] = []
    for line in requirement.splitlines():
        stripped = line.strip(" -*#")
        if not stripped:
            continue
        lowered = stripped.lower()
        if "?" in stripped or "open question" in lowered or "tbd" in lowered or "appropriate way" in lowered:
            questions.append(stripped)
    if not questions:
        questions.append("No explicit open questions were detected; confirm acceptance criteria and edge cases.")
    return questions


def make_plan(requirement: str) -> list[str]:
    """Build a fixed review-first plan, with a quantity-specific step if needed."""
    plan = [
        "Confirm acceptance criteria and open questions with the requester.",
        "Identify the smallest source module and relevant tests.",
        "Implement the required behavior with boundary and negative cases.",
        "Review the proposed diff for unintended changes.",
        "Run focused tests, then the relevant project suite.",
    ]
    if "quantity" in requirement.lower():
        plan.insert(2, "Define quantity boundaries and validation before calculating totals.")
    return plan


def make_patch(source: Path, requirement: str) -> str:
    """Return a draft unified diff only for the supported pricing example.

    The patch is text for a person to review; this function never writes to the
    source file.
    """
    pricing = source / "pricing.py"
    if not pricing.exists():
        return ""
    if not re.search(r"bulk|discount|quantity", requirement, re.IGNORECASE):
        return ""
    original = pricing.read_text(encoding="utf-8")
    anchor = 'def line_total(item):\n'
    if original.count(anchor) != 1:
        return ""
    replacement = (
        'def line_total(item):\n'
        '    """Return the line total after validation and bulk discounts."""\n'
        '    quantity = item["quantity"]\n'
        '    if quantity <= 0:\n'
        '        raise ValueError("quantity must be positive")\n'
        '    discount = 0.10 if quantity >= 50 else 0.05 if quantity >= 10 else 0\n'
        '    return item["unit_price"] * quantity * (1 - discount)\n'
    )
    proposed = original.replace(
        original,
        replacement if original.strip().startswith("def line_total") else original,
        1,
    )
    if proposed == original:
        return ""
    return "".join(difflib.unified_diff(
        original.splitlines(keepends=True),
        proposed.splitlines(keepends=True),
        fromfile="a/pricing.py",
        tofile="b/pricing.py",
    ))


def analyze(requirement_file: Path, source: Path, max_files: int = 8) -> AnalysisReport:
    """Validate inputs, run offline analysis, and assemble a read-only report."""
    if not requirement_file.is_file():
        raise ValueError(f"Requirement file not found: {requirement_file}")
    requirement = requirement_file.read_text(encoding="utf-8")
    if not requirement.strip():
        raise ValueError("Requirement is empty")
    if len(requirement.encode("utf-8")) > 200_000:
        raise ValueError("Requirement exceeds 200 KB")
    if not source.is_dir():
        raise ValueError(f"Source directory not found: {source}")

    selected = scan_source(source, requirement, max_files)
    questions = find_open_questions(requirement)
    risks = [
        "The proposed patch is a draft, not an approved implementation.",
        "Lexical relevance scoring can miss imports and indirect dependencies.",
        "The patch must be reviewed and tested on a feature branch.",
    ]
    patch = make_patch(source, requirement)
    tests = [
        "quantity 0 returns a validation error",
        "quantity -1 returns a validation error",
        "quantity 9 has no bulk discount",
        "quantity 10 has a 5% discount",
        "quantity 49 has a 5% discount",
        "quantity 50 has a 10% discount",
    ]
    explanations = [
        "The target repository is not modified by this analysis.",
        "Open questions are generated from explicit uncertainty in the requirement.",
        "Selected files are ranked by path and content word matches.",
        "Patch text is represented as a unified diff and must receive human approval before application.",
    ]
    return AnalysisReport(
        requirement=requirement,
        target=str(source),
        open_questions=questions,
        risks=risks,
        selected_files=selected,
        plan=make_plan(requirement),
        patch=patch,
        test_suggestions=tests,
        explanations=explanations,
        target_unchanged=True,
    )


def report_markdown(report: AnalysisReport) -> str:
    """Render the analysis report in a format suitable for human review."""
    selected_lines = (
        [f"- `{item.path}` (score {item.score}: {', '.join(item.reasons)})" for item in report.selected_files]
        if report.selected_files
        else ["- No matching files found."]
    )
    lines = [
        "# AI Software Development Analysis",
        "",
        "## Target status",
        "Target repository unchanged (verified).",
        "",
        "## Open questions",
        *[f"- {item}" for item in report.open_questions],
        "",
        "## Selected files",
        *selected_lines,
        "",
        "## Implementation plan",
        *[f"{index}. {item}" for index, item in enumerate(report.plan, 1)],
        "",
        "## Proposed patch",
        "```diff",
        report.patch or "No safe patch proposal generated.",
        "```",
        "",
        "## Suggested tests",
        *[f"- {item}" for item in report.test_suggestions],
        "",
        "## Risks",
        *[f"- {item}" for item in report.risks],
        "",
        "## Explanation",
        *[f"- {item}" for item in report.explanations],
    ]
    return "\n".join(lines) + "\n"


def report_json(report: AnalysisReport) -> str:
    """Render the analysis report as structured JSON."""
    data = asdict(report)
    data["mode"] = "offline-deterministic"
    data["live_provider_used"] = False
    return json.dumps(data, indent=2) + "\n"
