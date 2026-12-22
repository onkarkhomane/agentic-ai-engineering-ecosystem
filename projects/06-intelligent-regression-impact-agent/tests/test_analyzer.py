from pathlib import Path

import pytest

from regression_agent.analyzer import parse_diff, changed_module, dependency_graph, find_dependants, load_catalog, score_tests, analyze


def test_parse_diff_and_changed_file():
    """The diff reader finds changed files and added function names."""
    diff = 'diff --git a/pricing.py b/pricing.py\n+++ b/pricing.py\n@@ -1 +1 @@\n+def line_total():\n'

    files, symbols = parse_diff(diff)

    assert files == ["pricing.py"]
    assert symbols == ["line_total"]


def test_empty_diff_rejected():
    """An empty diff is rejected rather than appearing to have no impact."""
    with pytest.raises(ValueError, match="Diff is empty"):
        parse_diff("  ")


def test_module_name():
    """Repository paths are normalized to dotted Python module names."""
    assert changed_module("sample_app/shopkart/pricing.py") == "shopkart.pricing"


def test_dependency_graph_and_dependants():
    """Import relationships reveal direct and transitive dependants."""
    source = Path(__file__).resolve().parents[1] / "sample_app"

    graph = dependency_graph(source)
    dependants = find_dependants(graph, ["shopkart.pricing"])

    assert dependants["shopkart.cart"] == 1
    assert dependants["shopkart.checkout"] == 2


def test_catalog_loads():
    """The sample YAML catalog is read as structured test metadata."""
    catalog = load_catalog(Path(__file__).resolve().parents[1] / "sample_app" / "test_catalog.yaml")

    assert len(catalog["tests"]) == 3


def test_scoring_is_explainable():
    """A directly covering P1 test is prioritized with an explicit reason."""
    catalog = load_catalog(Path(__file__).resolve().parents[1] / "sample_app" / "test_catalog.yaml")

    selections, gaps = score_tests(catalog, ["shopkart.pricing"], ["line_total"], {"shopkart.cart": 1, "shopkart.checkout": 2})

    pricing = next(item for item in selections if item.id == "test_pricing_boundary")
    assert pricing.tier == "must-run"
    assert "direct coverage" in " ".join(pricing.reasons)


def test_gap_for_untested_changed_module():
    """The report calls out changed modules that have no catalog coverage."""
    catalog = load_catalog(Path(__file__).resolve().parents[1] / "sample_app" / "test_catalog.yaml")

    _, gaps = score_tests(catalog, ["shopkart.loyalty"], ["points_for"], {})

    assert any("shopkart.loyalty" in gap for gap in gaps)


def test_budget_is_reported(tmp_path):
    """An optional time budget is included in the impact report."""
    project = Path(__file__).resolve().parents[1]

    report = analyze(project / "sample_input" / "pricing_discount.diff",
                     project / "sample_app" / "test_catalog.yaml",
                     project / "sample_app", budget=1.0)

    assert report.budget_minutes == 1.0
