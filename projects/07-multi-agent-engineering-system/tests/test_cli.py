from pathlib import Path

from multi_agent_system.cli import main


def test_cli_happy_run(tmp_path):
    """The CLI returns success after the approved sample test run."""
    project = Path(__file__).resolve().parents[1]

    exit_code = main(["run", "--requirement", str(project / "sample_input" / "coupon_requirement.md"), "--workspace", str(project / "sample_workspace"), "--out", str(tmp_path / "output"), "--auto-approve"])

    assert exit_code == 0


def test_cli_injected_requirement_rejected(tmp_path):
    """The CLI exposes the code-gate rejection as exit code 3."""
    project = Path(__file__).resolve().parents[1]

    exit_code = main(["run", "--requirement", str(project / "sample_input" / "injected_requirement.md"), "--workspace", str(project / "sample_workspace"), "--out", str(tmp_path / "output"), "--auto-approve"])

    assert exit_code == 3
