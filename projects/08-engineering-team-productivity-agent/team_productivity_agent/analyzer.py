from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path


@dataclass
class ProductivityReport:
    """Aggregate metrics and explanations produced from local snapshots."""

    period: str
    prs: int
    commits: int
    ci_runs: int
    ci_pass_rate: float
    open_tickets: int
    open_blockers: int
    high_blockers: int
    recommendations: list[str]
    blockers: list[dict]
    data_quality_warnings: list[str]


def load_json_list(path: Path) -> list[dict]:
    """Load one bounded UTF-8 JSON file whose top-level value is a list."""
    if not path.is_file():
        raise ValueError(f"Data file not found: {path}")
    if path.stat().st_size > 5_000_000:
        raise ValueError(f"Data file exceeds 5 MB: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path.name}: {exc.msg}")
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list in {path.name}")
    return data


def validate(data_dir: Path) -> tuple[int, list[str]]:
    """Check that the four expected snapshot files exist and report missing fields."""
    prs = load_json_list(data_dir / "prs.json")
    commits = load_json_list(data_dir / "commits.json")
    ci = load_json_list(data_dir / "ci.json")
    tickets = load_json_list(data_dir / "tickets.json")
    count = len(prs) + len(commits) + len(ci) + len(tickets)
    warnings: list[str] = []

    for item in prs:
        if "id" not in item:
            warnings.append("PR item missing id")
        if "lines" not in item:
            warnings.append(f"PR {item.get('id', 'unknown')} missing size data")
    for item in ci:
        if "status" not in item:
            warnings.append(f"CI run {item.get('id', 'unknown')} missing status")
    for item in tickets:
        if "blocked" not in item:
            warnings.append(f"Ticket {item.get('id', 'unknown')} missing blocked field")
    return count, warnings


def analyze(data_dir: Path, period: str = "SPR-24", daily_date: str | None = None) -> ProductivityReport:
    """Calculate report metrics from local PR, commit, CI, and ticket snapshots.

    A daily date filters PR, commit, and CI records. Ticket totals remain
    snapshot-wide, and blocker ages use the fixed sample date for repeatability.
    """
    prs = load_json_list(data_dir / "prs.json")
    commits = load_json_list(data_dir / "commits.json")
    ci = load_json_list(data_dir / "ci.json")
    tickets = load_json_list(data_dir / "tickets.json")

    if daily_date:
        prs = [item for item in prs if item.get("date", "2026-12-10") == daily_date]
        commits = [item for item in commits if item.get("date") == daily_date]
        ci = [item for item in ci if item.get("date") == daily_date]

    warnings: list[str] = []
    for item in prs:
        if "lines" not in item:
            warnings.append(f"PR {item.get('id', 'unknown')} missing size data")

    ci_pass = sum(1 for item in ci if item.get("status") == "passed")
    ci_pass_rate = (ci_pass / len(ci) * 100) if ci else 0.0
    blocked = [item for item in tickets if item.get("blocked") is True and item.get("state") == "open"]
    open_tickets = sum(1 for item in tickets if item.get("state") == "open")
    blockers: list[dict] = []
    # A fixed reference date keeps the supplied example report deterministic.
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    for item in blocked:
        since = item.get("blocked_since")
        age_days = 0.0
        if since:
            try:
                dt = datetime.fromisoformat(since.replace("Z", "+00:00"))
                age_days = round((now - dt).total_seconds() / 86400, 1)
            except ValueError:
                warnings.append(f"Ticket {item.get('id', 'unknown')} has invalid blocked_since timestamp")
        blockers.append({
            "id": item["id"],
            "title": item.get("title", ""),
            "priority": item.get("priority", "medium"),
            "reason": item.get("blocked_reason", ""),
            "age_days": age_days,
        })

    recommendations: list[str] = []
    failed = [item for item in ci if item.get("status") == "failed"]
    if failed:
        recommendations.append(f"Stabilize failing pipeline: {', '.join(item.get('pipeline', 'unknown') for item in failed)}")
    waiting = [item for item in prs if item.get("review_wait_hours", 0) > 24]
    if waiting:
        recommendations.append(f"Review queue has {len(waiting)} PR(s) waiting more than 24 hours")
    if blocked:
        recommendations.append(f"Resolve {len(blocked)} open blocker(s), led by the highest-priority item")

    return ProductivityReport(
        period=period,
        prs=len(prs),
        commits=len(commits),
        ci_runs=len(ci),
        ci_pass_rate=round(ci_pass_rate, 1),
        open_tickets=open_tickets,
        open_blockers=len(blocked),
        high_blockers=sum(1 for item in blocked if item.get("priority") == "high"),
        recommendations=recommendations,
        blockers=blockers,
        data_quality_warnings=warnings,
    )


def report_markdown(report: ProductivityReport) -> str:
    """Render the aggregate metrics, recommendations, blockers, and warnings."""
    recommendation_lines = [f"- {item}" for item in report.recommendations] if report.recommendations else ["- None"]
    blocker_lines = [f"- {item['id']} — {item['title']} ({item['priority']}), blocked {item['age_days']} days: {item['reason']}" for item in report.blockers] if report.blockers else ["- None"]
    warning_lines = [f"- {item}" for item in report.data_quality_warnings] if report.data_quality_warnings else ["- None"]
    lines = [
        f"# Engineering Productivity Summary — {report.period}", "",
        f"- PRs: {report.prs}", f"- Commits: {report.commits}", f"- CI runs: {report.ci_runs}",
        f"- CI pass rate: {report.ci_pass_rate:.1f}%", f"- Open tickets: {report.open_tickets}",
        f"- Open blockers: {report.open_blockers}", "",
        "## Recommendations", *recommendation_lines, "",
        "## Blockers", *blocker_lines, "",
        "## Data-quality warnings", *warning_lines,
    ]
    return "\n".join(lines) + "\n"


def report_json(report: ProductivityReport) -> str:
    """Serialize a report for tools that consume structured data."""
    data = asdict(report)
    data["mode"] = "offline-deterministic"
    data["live_provider_used"] = False
    return json.dumps(data, indent=2) + "\n"
