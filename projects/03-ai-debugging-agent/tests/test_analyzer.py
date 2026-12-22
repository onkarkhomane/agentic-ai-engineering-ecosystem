from pathlib import Path

import pytest

from debug_agent.analyzer import analyze, locate_frame, parse_trace, redact, read_limited


def test_python_stack_trace_parsing_and_location():
    """Python traceback frames and exception details are extracted from text."""
    trace = 'Traceback (most recent call last):\n  File "/srv/app/orders/pricing.py", line 41, in compute_total\nKeyError: \'sku\'\n'

    frames, kind, message = parse_trace(trace)

    assert frames[0].file.endswith("app/orders/pricing.py")
    assert frames[0].line == 41
    assert kind == "KeyError"
    assert message == "'sku'"


def test_hypothesis_and_confirmed_status():
    """A proposed cause stays a hypothesis unless the user marks it confirmed."""
    trace = '  File "/srv/app/orders/pricing.py", line 41, in compute_total\nKeyError: \'sku\'\n'

    report = analyze(trace, project_prefix="app/")

    assert report.hypotheses
    assert report.hypotheses[0].status == "hypothesis"
    assert report.hypotheses[0].evidence

    confirmed = analyze(trace, project_prefix="app/", confirm="H1")
    assert confirmed.hypotheses[0].status == "confirmed_by_user"


def test_secret_redaction():
    """Personal and credential-like values are removed before reporting."""
    text = "user=developer@example.com password=db-secret jwt=eyJabc.123.def token=abc123 https://admin:pw@db.example.com"

    redacted, counts = redact(text)

    assert "developer@example.com" not in redacted
    assert "db-secret" not in redacted
    assert "abc123" not in redacted
    assert "pw@" not in redacted
    assert any(counts.values())


def test_failing_test_output():
    """Pytest-style failure text still produces a useful investigation."""
    report = analyze("FAILED tests/test_pricing.py::test_missing_sku - KeyError: 'sku'\n  File \"app/pricing.py\", line 41, in compute_total")

    assert report.error_kind == "AssertionError" or report.error_kind == "KeyError"
    assert report.hypotheses


def test_missing_diagnostics_are_reported():
    """The report points out context needed for a stronger investigation."""
    report = analyze("ValueError: invalid operation")

    assert "Missing request/correlation ID" in report.missing_diagnostics
    assert "Missing failing input or payload" in report.missing_diagnostics


def test_aws_and_private_key_material_are_redacted():
    """High-risk key and cookie values are masked and counted."""
    text = "AKIAIOSFODNN7EXAMPLE -----BEGIN PRIVATE KEY----- cookie=session=abc123"

    redacted, counts = redact(text)

    assert "AKIAIOSFODNN7EXAMPLE" not in redacted
    assert "BEGIN PRIVATE KEY" not in redacted
    assert "abc123" not in redacted
    assert counts["aws_key"] == 1
    assert counts["private_key"] == 1


def test_malformed_input_is_still_reported():
    """Unrecognized trace text yields an explicit unknown error, not a crash."""
    report = analyze("garbage text with no recognizable trace")

    assert report.error_kind == "UnknownError"
    assert report.frames == []


def test_large_input_is_rejected(tmp_path):
    """Inputs above the configured byte limit are rejected."""
    large = tmp_path / "large.log"
    large.write_text("x" * 100, encoding="utf-8")

    with pytest.raises(ValueError, match="limit"):
        read_limited(large, 10)


def test_readonly_source_is_unchanged(tmp_path):
    """Providing source context does not modify the source file."""
    source = tmp_path / "app"
    source.mkdir()
    target = source / "pricing.py"
    target.write_text("raise KeyError('sku')\n", encoding="utf-8")
    before = target.read_bytes()

    report = analyze("KeyError: 'sku'", source=str(source))

    assert target.read_bytes() == before
    assert report.target_unchanged is True


def test_project_prefix_locator_prefers_project_frame():
    """A matching application frame is preferred over a library frame."""
    trace = '  File "/lib/python/site.py", line 1, in run\n  File "/srv/app/pricing.py", line 41, in compute_total\n'
    frames, _, _ = parse_trace(trace)

    frame = locate_frame(frames, "app/")

    assert frame is not None
    assert frame.file == "/srv/app/pricing.py"
