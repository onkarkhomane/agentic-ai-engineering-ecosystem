from pathlib import Path

from dev_assistant.cli import main


def test_cli_analyze_writes_reports_without_changing_source(tmp_path):
    """The analyze command creates all report files and leaves source intact."""
    source = tmp_path / "src"
    source.mkdir()
    pricing = source / "pricing.py"
    pricing.write_text("def line_total(item):\n    return item['unit_price'] * item['quantity']\n", encoding="utf-8")
    requirement = tmp_path / "requirement.md"
    requirement.write_text("Bulk discount at 10 units and 50 units. Quantity must be positive.", encoding="utf-8")
    out = tmp_path / "output"

    exit_code = main([
        "analyze", "--requirement", str(requirement), "--source", str(source), "--out", str(out)
    ])

    assert exit_code == 0
    assert (out / "analysis.md").is_file()
    assert (out / "analysis.json").is_file()
    assert (out / "proposed_changes.patch").is_file()
    assert "quantity must be positive" not in pricing.read_text(encoding="utf-8")


def test_cli_rejects_output_inside_source(tmp_path):
    """The CLI rejects an output path that could add files to the target tree."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "pricing.py").write_text("def line_total(item):\n    pass\n", encoding="utf-8")
    requirement = tmp_path / "requirement.md"
    requirement.write_text("Add validation", encoding="utf-8")

    exit_code = main([
        "analyze", "--requirement", str(requirement), "--source", str(source), "--out", str(source / "output")
    ])

    assert exit_code == 2
