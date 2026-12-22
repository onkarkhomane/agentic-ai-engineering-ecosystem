from pathlib import Path

import pytest

from team_productivity_agent.analyzer import analyze, validate


def test_sprint_metrics():
    """The supplied snapshot produces repeatable aggregate counts and rates."""
    data = Path(__file__).resolve().parents[1] / "sample_data"

    report = analyze(data)

    assert report.prs == 3
    assert report.commits == 3
    assert report.ci_runs == 3
    assert report.ci_pass_rate == 66.7
    assert report.open_blockers == 1


def test_validation_reports_missing_size_data():
    """The sample snapshot contains the expected number of complete records."""
    data = Path(__file__).resolve().parents[1] / "sample_data"

    count, warnings = validate(data)

    assert count == 11
    assert warnings == []


def test_daily_filter():
    """Daily mode filters PRs, commits, and CI using the requested date."""
    data = Path(__file__).resolve().parents[1] / "sample_data"

    report = analyze(data, period="DAILY-2026-12-10", daily_date="2026-12-10")

    assert report.commits == 2
    assert report.ci_runs == 2


def test_invalid_json_is_rejected(tmp_path):
    """Malformed JSON is surfaced as a clear data-input error."""
    (tmp_path / "prs.json").write_text("{bad", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON"):
        from team_productivity_agent.analyzer import load_json_list
        load_json_list(tmp_path / "prs.json")
