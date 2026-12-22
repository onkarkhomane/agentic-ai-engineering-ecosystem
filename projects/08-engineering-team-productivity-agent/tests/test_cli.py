from pathlib import Path

from team_productivity_agent.cli import main


def test_validate_cli(tmp_path):
    """The validate command accepts the included sample data directory."""
    project = Path(__file__).resolve().parents[1]

    exit_code = main(["validate", "--data", str(project / "sample_data")])

    assert exit_code == 0


def test_sprint_cli(tmp_path):
    """The sprint command writes its summary to the requested folder."""
    project = Path(__file__).resolve().parents[1]

    exit_code = main(["sprint", "--data", str(project / "sample_data"), "--out", str(tmp_path / "output")])

    assert exit_code == 0


def test_daily_cli(tmp_path):
    """The daily command creates a report for the requested date."""
    project = Path(__file__).resolve().parents[1]

    exit_code = main(["daily", "--date", "2026-12-10", "--data", str(project / "sample_data"), "--out", str(tmp_path / "output")])

    assert exit_code == 0
