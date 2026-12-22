# P06 — Intelligent Regression Impact Agent

P06 compares a unified code diff with a YAML catalog that links tests to modules and symbols. It calculates explainable test scores, estimates run time, identifies catalog coverage gaps, and can display a simple Python import graph.

Use the result to help choose tests for review. It is not proof that tests outside the recommendation are safe to skip.

## What you will learn

- How to read added file and function names from a unified diff.
- How Python's AST can collect import statements without running the source.
- How graph traversal finds modules that depend on a changed module.
- How test metadata and scoring reasons can support a risk-based selection.
- How a run-time budget affects lower-priority selections.

## Execution flow

```text
Unified diff + YAML test catalog + optional source root
                         |
                         v
parse_diff() finds changed files and symbols
                         |
                         v
changed_module() maps file paths to catalog module names
                         |
                         v
AST import graph -> find_dependants()
                         |
                         v
score_tests() explains scores and coverage gaps
                         |
                         v
apply_budget() keeps must-run and fits lower tiers
                         |
                         v
impact_report.md and impact_report.json
```

Scores use direct module coverage, changed-symbol matches, transitive import distance, catalog priority, and critical-module settings. Each selected test includes the reasons that contributed to its score.
Scores of 70 or more are `must-run`, scores from 35 through 69 are `should-run`, and lower positive scores are `optional`. A zero score is `not-selected`.

## Important files and code

- `regression_agent/cli.py`: `build_parser()` defines `analyze` and `graph`; `main()` validates command inputs and writes reports.
- `regression_agent/analyzer.py`: `TestSelection` and `ImpactReport` hold results. The main helpers parse diffs, derive module names, build the AST-based import graph, find dependants, score tests, and apply a time budget.
- `sample_input/pricing_discount.diff`: example change to analyze.
- `sample_app/test_catalog.yaml`: maps tests to covered modules and priorities.
- `sample_app/shopkart/`: sample Python application used to illustrate imports.
- `sample_app/tests/test_pricing.py`: verifies the sample quantity threshold against the actual pricing function.
- `tests/`: verifies diff parsing, module mapping, graph traversal, scoring reasons, coverage gaps, budget reporting, and CLI errors.

The graph is based on static Python imports in the supplied source root. P06 does not import or execute the application code.

## Dependencies

- `PyYAML` reads the test catalog. P06 uses `yaml.safe_load()` so catalog text is loaded as data rather than arbitrary Python objects.
- `pytest` runs the tests.

## Run the sample analysis

From the P06 directory:

```bash
python3 -m pip install -r requirements.txt
python3 -m regression_agent.cli analyze --diff sample_input/pricing_discount.diff --catalog sample_app/test_catalog.yaml --source-root sample_app --budget-minutes 2 --out output/
```

Open `output/impact_report.md` for changed modules, dependants, test scores, selection tiers, reasons, coverage gaps, and the time estimate. `output/impact_report.json` contains the structured result.

Display the import graph:

```bash
python3 -m regression_agent.cli graph --source-root sample_app
```

The optional `--module` filter prints graph entries whose import list contains the exact supplied module name:

```bash
python3 -m regression_agent.cli graph --source-root sample_app --module shopkart.pricing
```

Run the tests:

```bash
python3 -m pytest -q
```

## Important decisions and limits

- Changed Python files are mapped to dotted module names so they can match catalog entries.
- Import edges are collected with the Python AST; dynamic imports and framework-specific dependencies may be missed.
- The analyzer depends on an accurate, maintained test catalog. Missing or stale mappings affect recommendations.
- `must-run` selections are retained even if they exceed the supplied budget; lower tiers are fitted after that.
- Duration is catalog-provided metadata, not a measured benchmark.
- P06 uses deterministic offline rules and does not run tests, infer all runtime dependencies, or call a live AI provider.

Try the [P06 practical exercise](../../learning-materials/README.md) with the sample diff and catalog.
