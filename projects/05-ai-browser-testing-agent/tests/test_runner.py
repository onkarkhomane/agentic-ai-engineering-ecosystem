from pathlib import Path

import pytest

from browser_agent.runner import load_scenario, validate_hosts, redact, run_scenario


def write_scenario(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "scenario.json"
    path.write_text(content, encoding="utf-8")
    return path


def test_load_valid_scenario(tmp_path):
    """A valid scenario file is parsed before the browser is launched."""
    path = write_scenario(tmp_path, '{"name":"demo","allowed_hosts":["127.0.0.1"],"steps":[{"action":"navigate","url":"http://127.0.0.1/"}]}')

    scenario = load_scenario(path)

    assert len(scenario["steps"]) == 1


def test_invalid_json_returns_input_error(tmp_path):
    """Malformed JSON is reported as an input error."""
    path = write_scenario(tmp_path, "{bad")

    with pytest.raises(ValueError, match="Invalid scenario JSON"):
        load_scenario(path)


def test_missing_scenario_returns_input_error(tmp_path):
    """A missing scenario path is rejected."""
    with pytest.raises(ValueError, match="Scenario file not found"):
        load_scenario(tmp_path / "missing.json")


def test_empty_steps_rejected(tmp_path):
    """An empty action list is not accepted as a successful test."""
    path = write_scenario(tmp_path, '{"steps":[]}')

    with pytest.raises(ValueError, match="cannot be empty"):
        load_scenario(path)


def test_unsupported_action_rejected(tmp_path):
    """Only implemented browser actions are allowed."""
    path = write_scenario(tmp_path, '{"steps":[{"action":"upload","target":"file"}]}')

    with pytest.raises(ValueError, match="unsupported action"):
        load_scenario(path)


def test_too_many_steps_rejected(tmp_path):
    """Scenario length is bounded to prevent unexpectedly long runs."""
    steps = [{"action":"screenshot","name":"x"}] * 26
    import json
    path = write_scenario(tmp_path, json.dumps({"steps": steps}))

    with pytest.raises(ValueError, match="more than 25"):
        load_scenario(path)


def test_external_host_rejected(tmp_path):
    """Navigation outside the default host allowlist is blocked."""
    path = write_scenario(tmp_path, '{"allowed_hosts":["127.0.0.1"],"steps":[{"action":"navigate","url":"https://example.com/"}]}')

    scenario = load_scenario(path)
    with pytest.raises(ValueError, match="not allowlisted"):
        validate_hosts(scenario)


def test_credentials_are_redacted():
    """Sensitive values are masked before report text is stored."""
    text = "password=secret123 Bearer abc.def"

    redacted = redact(text)

    assert "secret123" not in redacted
    assert "abc.def" not in redacted
    assert "[REDACTED]" in redacted


def test_url_credentials_are_redacted_in_json(tmp_path):
    """JSON serialization also redacts credentials embedded in a URL."""
    from browser_agent.runner import ExecutionReport, StepResult, report_json
    report = ExecutionReport("name", "https://user:password@127.0.0.1/", "passed",
                             [StepResult(1, "navigate", "https://user:password@127.0.0.1/", "passed", 1, "ok")],
                             [], "")

    rendered = report_json(report)

    assert "password" not in rendered
    assert "[REDACTED]" in rendered


def test_scenario_cannot_expand_allowlist(tmp_path):
    """A scenario cannot grant itself access to a new host."""
    path = write_scenario(tmp_path, '{"allowed_hosts":["example.com"],"steps":[{"action":"navigate","url":"https://example.com/"}]}')
    scenario = load_scenario(path)

    with pytest.raises(ValueError, match="not allowlisted"):
        validate_hosts(scenario)


def test_real_demo_browser_run(tmp_path):
    """The local sample workflow completes in a real headless Chromium browser."""
    project = Path(__file__).resolve().parents[1]
    scenario = project / "sample_input" / "login_todo.json"
    out = tmp_path / "output"

    from demo_app.server import HTTPServer, Handler
    import threading
    server = HTTPServer(("127.0.0.1", 8765), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        report = run_scenario(scenario, out, password="secret123", headless=True, timeout=5000)
    finally:
        server.shutdown()
        server.server_close()

    assert report.status == "passed"
    assert len(report.steps) == 11
    assert report.screenshots
