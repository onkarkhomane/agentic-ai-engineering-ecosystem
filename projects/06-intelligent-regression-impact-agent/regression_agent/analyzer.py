from __future__ import annotations

import ast
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml


@dataclass
class TestSelection:
    """A catalog test's score, suggested tier, explanation, and estimated time."""

    id: str
    score: int
    tier: str
    reasons: list[str]
    duration_minutes: float


@dataclass
class ImpactReport:
    """All changed-code, dependency, and selected-test analysis results."""

    changed_modules: list[str]
    changed_symbols: list[str]
    dependants: dict[str, int]
    selections: list[TestSelection]
    gaps: list[str]
    budget_minutes: float | None
    estimated_minutes: float


def parse_diff(diff_text: str) -> tuple[list[str], list[str]]:
    """Extract changed file paths and added Python function/class names."""
    if not diff_text.strip():
        raise ValueError("Diff is empty")
    if len(diff_text.encode("utf-8")) > 2_000_000:
        raise ValueError("Diff exceeds 2 MB")
    changed_files: list[str] = []
    symbols: list[str] = []
    current = None
    for raw in diff_text.splitlines():
        match = re.match(r"\+\+\+ b/(.+)", raw)
        if match:
            current = match.group(1)
            if current not in changed_files:
                changed_files.append(current)
            continue
        if current and raw.startswith("+") and not raw.startswith("+++"):
            code = raw[1:].strip()
            symbol_match = re.match(r"(?:async\s+)?def\s+(\w+)|class\s+(\w+)", code)
            if symbol_match:
                symbols.append(symbol_match.group(1) or symbol_match.group(2))
    if not changed_files:
        raise ValueError("Diff contains no changed files")
    return changed_files, list(dict.fromkeys(symbols))


def changed_module(path: str) -> str:
    """Convert a repository file path to the catalog's dotted module format."""
    path = path.replace("\\", "/")
    if "/" in path:
        path = path.rsplit("/", 1)[0] + "/" + Path(path).stem
    else:
        path = Path(path).stem
    path = path.replace("sample_app/", "")
    parts = [part for part in path.split("/") if part not in ("src", "tests")]
    if parts:
        return ".".join(parts)
    return Path(path).stem


def dependency_graph(source_root: Path) -> dict[str, list[str]]:
    """Read Python imports into a module-to-imports graph.

    Files that cannot be parsed or decoded are skipped so one broken file does
    not prevent impact analysis for the rest of the source tree.
    """
    graph: dict[str, list[str]] = {}
    for path in source_root.rglob("*.py"):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError, OSError):
            continue
        module = module_name(source_root, path)
        imports: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        graph[module] = list(dict.fromkeys(imports))
    return graph


def module_name(source_root: Path, path: Path) -> str:
    """Return a Python file's dotted name relative to the source root."""
    relative = path.relative_to(source_root).as_posix()
    parts = relative.split("/")
    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    else:
        parts[-1] = Path(parts[-1]).stem
    return ".".join(parts)


def find_dependants(graph: dict[str, list[str]], changed: list[str]) -> dict[str, int]:
    """Find modules that import changed modules, recording shortest distance."""
    distances: dict[str, int] = {}
    queue = [(module, 0) for module in changed]
    seen = set(changed)
    while queue:
        target, distance = queue.pop(0)
        # Walk outward from each changed module to identify tests' indirect
        # dependencies, while `seen` prevents cycles from being revisited.
        for dependant, imports in graph.items():
            if dependant in seen:
                continue
            if any(target == imported or imported.startswith(target + ".") for imported in imports):
                seen.add(dependant)
                distances[dependant] = distance + 1
                queue.append((dependant, distance + 1))
    return distances


def load_catalog(path: Path) -> dict:
    """Load a bounded YAML test catalog using the safe YAML parser."""
    if not path.is_file():
        raise ValueError(f"Catalog file not found: {path}")
    if path.stat().st_size > 1_000_000:
        raise ValueError("Catalog exceeds 1 MB")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML catalog: {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("tests"), list):
        raise ValueError("Catalog must contain a tests list")
    return data


def score_tests(catalog: dict, changed_modules: list[str], changed_symbols: list[str],
               dependants: dict[str, int]) -> tuple[list[TestSelection], list[str]]:
    """Score catalog tests using direct coverage, symbols, and import distance."""
    selections: list[TestSelection] = []
    gaps: list[str] = []
    catalog_ids: set[str] = set()
    covered_changed = set(changed_modules)

    for test in catalog["tests"]:
        test_id = test.get("id")
        if not test_id:
            continue
        catalog_ids.add(test_id)
        score = 0
        reasons: list[str] = []
        covers = set(test.get("covers", []))
        symbols = set(test.get("symbols", []))

        for module in changed_modules:
            if module in covers:
                score += 50
                reasons.append(f"direct coverage: {module}")
            if module in dependants:
                continue
        overlap = symbols & set(changed_symbols)
        if overlap:
            score += 15
            reasons.append("symbol reference: " + ", ".join(sorted(overlap)))
        for module, distance in dependants.items():
            if module in covers:
                points = int(round(30 * (0.5 ** max(distance - 1, 0))))
                score += points
                reasons.append(f"transitive impact: {module} at distance {distance}")

        if score:
            if test.get("priority") == "P1":
                score += 10
                reasons.append("P1 priority boost")
            elif test.get("priority") == "P2":
                score += 5
                reasons.append("P2 priority boost")
            if module := next((m for m in changed_modules if m in catalog.get("critical_modules", [])), None):
                score += 15
                reasons.append(f"critical module: {module}")
            score = min(score, 100)
            if score >= 70:
                tier = "must-run"
            elif score >= 35:
                tier = "should-run"
            else:
                tier = "optional"
        else:
            tier = "not-selected"

        selections.append(TestSelection(test_id, score, tier, reasons,
                                        float(test.get("duration_minutes", 1.0))))

    covered_modules = {module for test in catalog["tests"] for module in test.get("covers", [])}
    for module in covered_changed:
        if module not in covered_modules:
            gaps.append(f"No catalogued test covers changed module {module}")
    selections.sort(key=lambda item: (-item.score, item.id))
    return selections, gaps


def apply_budget(selections: list[TestSelection], budget: float | None) -> list[TestSelection]:
    """Keep all must-run tests, then fit lower tiers in score order to budget."""
    if budget is None:
        return selections
    must = [item for item in selections if item.tier == "must-run"]
    must_minutes = sum(item.duration_minutes for item in must)
    remaining = max(budget - must_minutes, 0)
    keep = set(item.id for item in must)
    for item in selections:
        if item.tier in ("should-run", "optional") and remaining >= item.duration_minutes:
            keep.add(item.id)
            remaining -= item.duration_minutes
    return [item for item in selections if item.id in keep or item.tier == "not-selected"]


def analyze(diff_path: Path, catalog_path: Path, source_root: Path | None = None,
            budget: float | None = None) -> ImpactReport:
    """Combine diff, optional import graph, catalog, scoring, and time budget."""
    diff_text = diff_path.read_text(encoding="utf-8")
    files, symbols = parse_diff(diff_text)
    modules = []
    for file in files:
        module = changed_module(file)
        if module:
            modules.append(module)
    modules = list(dict.fromkeys(modules))

    graph = dependency_graph(source_root) if source_root and source_root.is_dir() else {}
    dependants = find_dependants(graph, modules)
    catalog = load_catalog(catalog_path)
    selections, gaps = score_tests(catalog, modules, symbols, dependants)
    selections = apply_budget(selections, budget)
    estimated = sum(item.duration_minutes for item in selections if item.tier in ("must-run", "should-run", "optional"))
    return ImpactReport(modules, symbols, dependants, selections, gaps, budget, estimated)


def report_markdown(report: ImpactReport) -> str:
    """Render a reviewable report with selection reasons and coverage gaps."""
    dependant_lines = ([f"- `{module}`: distance {distance}" for module, distance in report.dependants.items()]
                       if report.dependants else ["- None identified."])
    gap_lines = [f"- {item}" for item in report.gaps] if report.gaps else ["- None identified."]
    lines = ["# Regression Impact Report", "", "DISCLAIMER: decision support, not a substitute for complete risk-based test planning.", "",
             "## Changed scope", *[f"- `{item}`" for item in report.changed_modules], "",
             "## Dependants", *dependant_lines, "",
             "## Recommended tests"]
    lines += ["| Test | Score | Tier | Duration | Reasons |", "|---|---:|---|---:|---|"]
    for item in report.selections:
        lines.append(f"| {item.id} | {item.score} | {item.tier} | {item.duration_minutes:.1f} min | {'; '.join(item.reasons) or 'not selected'} |")
    lines += ["", "## Gaps", *gap_lines]
    if report.budget_minutes is not None:
        lines += ["", f"Budget: {report.budget_minutes:.1f} minutes", f"Estimated selected time: {report.estimated_minutes:.1f} minutes"]
    return "\n".join(lines) + "\n"


def report_json(report: ImpactReport) -> str:
    """Serialize the analysis result with explicit offline-mode metadata."""
    data = asdict(report)
    data["mode"] = "offline-deterministic"
    data["live_provider_used"] = False
    return json.dumps(data, indent=2) + "\n"
