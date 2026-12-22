from pathlib import Path

import pytest

from code_review_agent.reviewer import (
    deduplicate,
    parse_diff,
    redact,
    review_diff,
    review_source,
    static_findings,
)


def test_source_review_finds_quality_bug_and_security(tmp_path):
    """Supported source patterns are reported while the reviewed file stays unchanged."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "app.py").write_text(
        'PASSWORD = "super-secret-value"\n'
        'def load(items=[]):\n'
        '    try:\n'
        '        return eval(items)\n'
        '    except:\n'
        '        return None\n',
        encoding="utf-8",
    )

    before = (source / "app.py").read_bytes()
    report = review_source(source)

    assert (source / "app.py").read_bytes() == before
    assert report.target_unchanged is True
    rules = {finding.rule for finding in report.findings}
    assert {"SEC001", "SEC002", "BUG002", "BUG003"} <= rules


def test_file_and_line_references_are_available(tmp_path):
    """Findings point to the source file and the exact matched line."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "db.py").write_text("username = 'admin'\nquery = f\"SELECT * FROM users WHERE name='{username}'\"\n", encoding="utf-8")

    report = review_source(source)

    sql = [finding for finding in report.findings if finding.rule == "SEC003"]
    assert sql
    assert sql[0].file == "db.py"
    assert sql[0].line == 2


def test_printed_password_is_not_reported_as_hardcoded_secret():
    """A password mention in a print statement is a logging issue, not a literal secret."""
    findings = static_findings("app.py", 'print("login", username, password)', 1)

    assert not any(item.rule == "SEC001" for item in findings)
    assert any(item.rule == "SEC004" for item in findings)


def test_duplicate_findings_are_removed():
    """Repeated rule matches receive only one stable finding ID."""
    first = static_findings("app.py", "except:", 10)[0]
    second = static_findings("app.py", "except:", 10)[0]

    findings = deduplicate([first, second])

    assert len(findings) == 1
    assert findings[0].id == "F001"


def test_secret_redaction():
    """Sensitive evidence is redacted before it can appear in reports."""
    text = "token=abc12345"

    redacted = redact(text)

    assert "abc12345" not in redacted
    assert "[REDACTED]" in redacted


def test_diff_parser_tracks_added_line_numbers():
    """Added diff lines use their line numbers in the new version of the file."""
    diff = "diff --git a/app.py b/app.py\n+++ b/app.py\n@@ -1,1 +1,3 @@\n+one\n+two\n"

    parsed = parse_diff(diff)

    assert parsed["app.py"] == [(1, "one"), (2, "two")]


def test_review_diff_rejects_empty_input():
    """An empty diff is rejected instead of producing a misleading clean report."""
    with pytest.raises(ValueError, match="Diff is empty"):
        review_diff("  \n")


def test_review_source_rejects_missing_directory(tmp_path):
    """A missing source path is reported as an input error."""
    with pytest.raises(ValueError, match="Source directory not found"):
        review_source(tmp_path / "missing")


def test_unsupported_file_is_reported(tmp_path):
    """Unsupported file types are listed, not treated as reviewed source."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "image.png").write_bytes(b"\x89PNG")

    report = review_source(source)

    assert report.files_reviewed == 0
    assert report.unsupported_files == ["image.png"]
    assert report.findings == []


def test_severity_order_and_recommendation(tmp_path):
    """High-risk findings appear first and request changes."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "security.py").write_text("cursor.execute(f\"SELECT * FROM users WHERE id={id}\")\n", encoding="utf-8")

    report = review_source(source)

    assert report.findings[0].severity == "critical"
    assert report.recommendation == "changes requested"
