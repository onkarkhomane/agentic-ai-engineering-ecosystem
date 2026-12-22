from regression_agent.cli import main


def test_analyze_cli_writes_reports(tmp_path):
    """The CLI creates Markdown and JSON impact reports from a diff and catalog."""
    project = tmp_path / "project"
    project.mkdir()
    diff = project / "change.diff"
    diff.write_text('+++ b/sample_app/shopkart/pricing.py\n@@ -1 +1 @@\n+def line_total():\n', encoding="utf-8")
    catalog = project / "catalog.yaml"
    catalog.write_text("critical_modules: []\ntests:\n  - id: test_pricing\n    covers: [shopkart.pricing]\n    priority: P1\n", encoding="utf-8")
    out = tmp_path / "output"

    exit_code = main(["analyze", "--diff", str(diff), "--catalog", str(catalog), "--out", str(out)])

    assert exit_code == 0
    assert (out / "impact_report.md").is_file()
    assert (out / "impact_report.json").is_file()


def test_missing_diff_returns_input_error(tmp_path):
    """A missing diff file returns the input-error status."""
    exit_code = main(["analyze", "--diff", str(tmp_path / "missing.diff"), "--catalog", str(tmp_path / "catalog.yaml"), "--out", str(tmp_path / "output")])

    assert exit_code == 2


def test_negative_budget_rejected(tmp_path):
    """A non-positive test-time budget is rejected before analysis."""
    project = tmp_path
    diff = project / "change.diff"
    diff.write_text('+++ b/pricing.py\n@@ -1 +1 @@\n+def line_total():\n', encoding="utf-8")
    catalog = project / "catalog.yaml"
    catalog.write_text("tests: []\n", encoding="utf-8")

    exit_code = main(["analyze", "--diff", str(diff), "--catalog", str(catalog), "--budget-minutes", "-1", "--out", str(tmp_path / "output")])

    assert exit_code == 2
