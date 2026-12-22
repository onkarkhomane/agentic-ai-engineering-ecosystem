from browser_agent.cli import main


def test_validate_scenario(tmp_path):
    """The CLI validates a JSON scenario without starting the browser."""
    scenario = tmp_path / "scenario.json"
    scenario.write_text('{"steps":[{"action":"navigate","url":"http://127.0.0.1/"}]}', encoding="utf-8")

    exit_code = main(["validate", "--scenario", str(scenario)])

    assert exit_code == 0


def test_missing_scenario_returns_input_error(tmp_path):
    """A missing scenario returns the CLI input-error status."""
    exit_code = main(["run", "--scenario", str(tmp_path / "missing.json"), "--out", str(tmp_path / "output")])

    assert exit_code == 2
