from pathlib import Path

import pytest

from dev_assistant.analyzer import analyze, find_open_questions, scan_source


def test_analysis_is_read_only(tmp_path):
    """Analysis produces a draft patch and test ideas without editing its target."""
    source = tmp_path / "src"
    source.mkdir()
    pricing = source / "pricing.py"
    pricing.write_text("def line_total(item):\n    return item['unit_price'] * item['quantity']\n", encoding="utf-8")
    requirement = tmp_path / "requirement.md"
    requirement.write_text("Bulk discount at 10 units and 50 units. Quantity must be positive.", encoding="utf-8")

    before = pricing.read_bytes()
    report = analyze(requirement, source)

    assert pricing.read_bytes() == before
    assert report.target_unchanged is True
    assert report.selected_files
    assert report.patch.startswith("--- a/pricing.py")
    assert any("quantity 0" in item for item in report.test_suggestions)


def test_secret_files_are_skipped(tmp_path):
    """Credential-like files are excluded from relevance scanning."""
    source = tmp_path / "src"
    source.mkdir()
    (source / ".env").write_text("API_KEY=bulk quantity discount", encoding="utf-8")
    (source / "pricing.py").write_text("bulk quantity discount", encoding="utf-8")

    found = scan_source(source, "bulk quantity discount")

    assert [item.path for item in found] == ["pricing.py"]


def test_open_questions_are_detected():
    """Visible uncertainty markers are returned as open questions."""
    questions = find_open_questions("# Req\nOpen question: per line or whole order?\nTBD\n")

    assert any("per line" in item for item in questions)


@pytest.mark.parametrize(
    "suggestion",
    [
        "quantity 0 returns a validation error",
        "quantity -1 returns a validation error",
        "quantity 9 has no bulk discount",
        "quantity 10 has a 5% discount",
        "quantity 49 has a 5% discount",
        "quantity 50 has a 10% discount",
    ],
)
def test_boundary_cases_are_suggested(tmp_path, suggestion):
    """The report includes concrete edge cases a developer can verify."""
    source = tmp_path / "source"
    source.mkdir()
    (source / "pricing.py").write_text("def line_total(item):\n    pass\n", encoding="utf-8")
    requirement = tmp_path / "requirement.md"
    requirement.write_text(
        "Quantity must be positive; discounts at 10 and 50 units",
        encoding="utf-8",
    )

    report = analyze(requirement, source)

    assert suggestion in report.test_suggestions
