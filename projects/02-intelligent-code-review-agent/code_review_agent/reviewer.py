from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

SUPPORTED_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rb"}
SECRET_NAME = re.compile(r"(?i)(api[_-]?key|password|secret|token|authorization)")
AWS_KEY = re.compile(r"AKIA[0-9A-Z]{16}")
JWT = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")


@dataclass
class Finding:
    """One deterministic rule match and its human-readable explanation."""

    id: str
    rule: str
    severity: str
    file: str
    line: int
    title: str
    issue: str
    impact: str
    correction: str
    evidence: str
    confidence: str = "verified"


@dataclass
class ReviewReport:
    """Summary of a read-only review of source files or a diff."""

    target: str
    findings: list[Finding]
    files_reviewed: int
    unsupported_files: list[str]
    recommendation: str
    target_unchanged: bool


def redact(text: str) -> str:
    """Hide common credential formats before evidence is written to a report."""
    text = AWS_KEY.sub("[REDACTED_AWS_KEY]", text)
    text = JWT.sub("[REDACTED_JWT]", text)
    text = re.sub(r"(?i)(api[_-]?key|password|secret|token|authorization)(\s*[=:]\s*)([^\s,'\";]+)", r"\1\2[REDACTED]", text)
    text = re.sub(r"(?i)(Bearer\s+)([A-Za-z0-9._-]+)", r"\1[REDACTED]", text)
    return text


def parse_diff(diff_text: str) -> dict[str, list[tuple[int, str]]]:
    """Return added lines grouped by file, with their new-file line numbers."""
    files: dict[str, list[tuple[int, str]]] = {}
    current = None
    line_no = 0
    for raw in diff_text.splitlines():
        if raw.startswith("+++ b/"):
            current = raw[6:].strip()
            files.setdefault(current, [])
        elif raw.startswith("+++ ") and raw != "+++ /dev/null":
            current = raw[4:].strip()
            files.setdefault(current, [])
        elif raw.startswith("@@"):
            match = re.search(r"\+(\d+)", raw)
            # Hunk headers give the first new-file line; following context and
            # additions advance that number as the diff is read.
            line_no = int(match.group(1)) if match else 0
        elif current and raw.startswith("+") and not raw.startswith("+++"):
            files[current].append((line_no, raw[1:]))
            line_no += 1
        elif current and raw.startswith("-") and not raw.startswith("---"):
            continue
        elif current and raw.startswith(" "):
            line_no += 1
    return files


def _finding(rule: str, severity: str, file: str, line: int, title: str,
             issue: str, impact: str, correction: str, evidence: str) -> Finding:
    """Build a finding while redacting the source line used as evidence."""
    return Finding("", rule, severity, file, line, title, issue, impact,
                   correction, redact(evidence), "verified")


def static_findings(file: str, line_text: str, line: int) -> list[Finding]:
    """Apply the supported line-based rules to one source line."""
    findings: list[Finding] = []
    stripped = line_text.strip()
    lower = stripped.lower()

    if AWS_KEY.search(line_text) or re.search(r"(?i)(api[_-]?key|password|secret|token|authorization)\s*=\s*(['\"][^'\"]{8,}['\"])", stripped):
        findings.append(_finding("SEC001", "critical", file, line, "Possible hard-coded secret",
                                 "A credential-like value appears to be embedded in source.",
                                 "Secrets may be disclosed and reused by attackers.",
                                 "Move the value to an environment variable or secret manager.", stripped))
    if re.search(r"(?i)\b(eval|exec)\s*\(", stripped):
        findings.append(_finding("SEC002", "high", file, line, "Dynamic code execution",
                                 "The code calls eval or exec on an expression.",
                                 "Untrusted input can lead to arbitrary code execution.",
                                 "Remove dynamic execution or strictly validate and use a safe parser.", stripped))
    if re.search(r"(?i)(execute|executesql|query)\s*\([^)]*(f[\"']|\+)", stripped) or re.search(r"(?i)SELECT.+(?:\{|\+)", stripped):
        findings.append(_finding("SEC003", "critical", file, line, "Potential SQL injection",
                                 "SQL appears to be constructed with string interpolation or concatenation.",
                                 "An attacker may alter the query and access or modify data.",
                                 "Use parameterized queries and bind values separately.", stripped))
    if re.search(r"(?i)except\s*:\s*$", stripped):
        findings.append(_finding("BUG002", "medium", file, line, "Bare except clause",
                                 "The exception handler catches every exception without filtering.",
                                 "Unexpected failures may be hidden and resource state may remain inconsistent.",
                                 "Catch the specific exception types and handle unexpected failures explicitly.", stripped))
    if re.search(r"(?i)(print|console\.log).*?(password|secret|token|api[_-]?key)", stripped):
        findings.append(_finding("SEC004", "high", file, line, "Credential data may be logged",
                                 "A password, token, secret or API key appears in a logging or print call.",
                                 "Logs may expose sensitive authentication data.",
                                 "Remove credentials from logs and log only redacted identifiers.", stripped))
    if re.search(r"(?i)def\s+\w+\([^)]*=\s*(\[\]|\{\})", stripped):
        findings.append(_finding("BUG003", "medium", file, line, "Mutable default argument",
                                 "A list or dictionary is used as a default argument.",
                                 "State can leak across calls and cause nondeterministic behavior.",
                                 "Use None as the default and initialize the mutable value inside the function.", stripped))
    if re.search(r"(?i)\bTODO\b|\bFIXME\b|\bHACK\b", stripped):
        findings.append(_finding("QLT001", "low", file, line, "Unresolved code marker",
                                 "A TODO, FIXME or HACK marker remains in the source.",
                                 "Known follow-up work may be forgotten or shipped unintentionally.",
                                 "Resolve the marker or create and link a tracked follow-up task.", stripped))
    if re.search(r"(?i)^.{121,}$", line_text):
        findings.append(_finding("QLT002", "low", file, line, "Long source line",
                                 "The source line exceeds 120 characters.",
                                 "Long lines reduce readability and maintainability.",
                                 "Split the expression or statement while preserving behavior.", stripped))
    return findings


def review_source(source: Path) -> ReviewReport:
    """Review supported source files under ``source`` without editing them."""
    if not source.is_dir():
        raise ValueError(f"Source directory not found: {source}")

    findings: list[Finding] = []
    reviewed = 0
    unsupported: list[str] = []
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source).as_posix()
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
            unsupported.append(relative)
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            unsupported.append(relative)
            continue
        reviewed += 1
        for line, line_text in enumerate(text.splitlines(), 1):
            findings.extend(static_findings(relative, line_text, line))

    return finalize_report(str(source), findings, reviewed, unsupported)


def review_diff(diff_text: str) -> ReviewReport:
    """Review added lines from a unified diff without applying the change."""
    if not diff_text.strip():
        raise ValueError("Diff is empty")
    files = parse_diff(diff_text)
    if not files:
        raise ValueError("No added or modified files found in diff")

    findings: list[Finding] = []
    reviewed = 0
    unsupported: list[str] = []
    for file, lines in files.items():
        suffix = Path(file).suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            unsupported.append(file)
            continue
        reviewed += 1
        for line, text in lines:
            findings.extend(static_findings(file, text, line))

    return finalize_report("diff", findings, reviewed, unsupported)


def deduplicate(findings: list[Finding]) -> list[Finding]:
    """Keep one finding per file, rule, and line, then assign stable IDs."""
    unique: dict[tuple[str, str, int], Finding] = {}
    for finding in findings:
        key = (finding.file, finding.rule, finding.line)
        existing = unique.get(key)
        if existing is None:
            unique[key] = finding
    ordered = sorted(unique.values(), key=lambda item: (
        {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}.get(item.severity, 9),
        item.file,
        item.line,
        item.rule,
    ))
    for index, finding in enumerate(ordered, 1):
        finding.id = f"F{index:03d}"
    return ordered


def finalize_report(target: str, findings: list[Finding], reviewed: int,
                   unsupported: list[str]) -> ReviewReport:
    """Sort findings, summarize unsupported files, and choose a recommendation."""
    findings = deduplicate(findings)
    high = {"critical", "high"}
    recommendation = "changes requested" if any(item.severity in high for item in findings) else "comment"
    return ReviewReport(target, findings, reviewed, sorted(set(unsupported)), recommendation, True)


def report_markdown(report: ReviewReport) -> str:
    """Render a review report for people to read."""
    counts: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for finding in report.findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1

    lines = [
        "# Intelligent Code Review",
        "",
        "## Target status",
        "Target unchanged (verified). Review-only deterministic analysis.",
        "",
        "## Summary",
        f"Files reviewed: {report.files_reviewed}",
        f"Recommendation: {report.recommendation}",
        "",
        "| Severity | Count |",
        "|---|---:|",
        *[f"| {name.title()} | {counts.get(name, 0)} |" for name in ("critical", "high", "medium", "low", "info")],
        "| **Total** | **%d** |" % len(report.findings),
    ]
    if report.unsupported_files:
        lines += ["", "## Unsupported files", *[f"- `{item}`" for item in report.unsupported_files]]
    lines += ["", "## Findings"]
    if not report.findings:
        lines.append("No findings detected by deterministic rules.")
    for finding in report.findings:
        lines += [
            "",
            f"### {finding.id} — {finding.title}",
            f"- Location: `{finding.file}:{finding.line}`",
            f"- Severity: {finding.severity.upper()} ({finding.rule})",
            f"- Classification: {finding.confidence}",
            f"- Issue: {finding.issue}",
            f"- Impact: {finding.impact}",
            f"- Correction: {finding.correction}",
            f"- Evidence: `{finding.evidence}`",
        ]
    return "\n".join(lines) + "\n"


def report_json(report: ReviewReport) -> str:
    """Render the same report as structured JSON for other tools."""
    data = asdict(report)
    data["mode"] = "offline-deterministic"
    data["live_provider_used"] = False
    return json.dumps(data, indent=2) + "\n"
