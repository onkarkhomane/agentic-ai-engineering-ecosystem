# P02 — Intelligent Code Review Agent

P02 is a small, local code-review practice tool. It checks supported source files or the added lines in a unified diff for a fixed set of security, bug, and code-quality patterns. It creates a report; it does not change the files.

## What you will learn

- How a command-line interface passes input to analysis functions.
- How a static rule can inspect source text and report a file and line.
- Why reports should redact secret-like evidence.
- How a severity threshold can make a command return a non-zero status.
- Why rule-based findings need human review.

## How it works

```text
Source folder or diff
        |
        v
CLI validates input and output location
        |
        v
review_source() or review_diff()
        |
        v
Line-based rules -> deduplicate and rank findings
        |
        v
Markdown and/or JSON report -> optional severity gate
```

`review_source()` inspects each supported file. `review_diff()` extracts and checks added lines from a unified diff. The same finalization step assigns stable finding IDs, orders findings, and selects a recommendation. Before evidence is included in a finding, `redact()` masks common credential formats.

## Important files and code

- `code_review_agent/cli.py` defines `build_parser()` and `main()`. The CLI checks paths, reads input, writes selected report formats, and returns exit codes.
- `code_review_agent/reviewer.py` contains the data classes `Finding` and `ReviewReport`, the diff parser, redaction, static rules, and report renderers.
- `sample_input/` contains a reviewable source example and diff.
- `tests/` covers findings, line references, redaction, diff parsing, invalid inputs, report creation, and the severity gate.

The rule checks are intentionally local and readable in `static_findings()`. They match text patterns; they do not parse every language's syntax or understand program behavior.

## Dependency

The runtime uses Python's standard library. `requirements.txt` pins `pytest`, which is needed to run the test suite; it is not required for the review CLI itself.

## Run it

From the P02 directory:

```bash
python3 -m pip install -r requirements.txt
```

Review the example source:

```bash
python3 -m code_review_agent.cli review --source sample_input --out output/source
```

Review the example diff:

```bash
python3 -m code_review_agent.cli review --diff sample_input/feature_login.diff --out output/diff
```

Open `output/diff/review.md` for the readable report and `output/diff/review.json` for structured findings. Depending on the `--format` option, the CLI writes Markdown, JSON, or both.

Use the optional severity gate:

```bash
python3 -m code_review_agent.cli review --diff sample_input/feature_login.diff --out output/gate --format json --fail-on high
```

Exit code `4` means a finding met the requested threshold; it does not mean the CLI crashed. Exit code `2` indicates invalid input or an unsafe output location. Other runtime failures return `1`.

Run the tests:

```bash
python3 -m pytest -q
```

## What to inspect in the report

Each finding includes a rule ID, severity, file, line, issue, impact, suggested correction, and redacted evidence. The report also shows unsupported files and an overall recommendation. No findings means only that the fixed rules did not match; it is not proof that the change is safe.

## Practice

Try changing a line in a copy of `sample_input/feature_login.diff`, rerun the diff command, and compare the findings. Avoid putting real credentials or private source in sample data. See the [P02 practical exercise](../../learning-materials/README.md) for a guided task.

## Limits

- The rules are line-based text checks and may miss issues or report false positives.
- Only the listed source suffixes are checked; other files are reported as unsupported.
- Diff review focuses on added lines, so it does not perform a full repository review.
- P02 does not use a live AI provider, automatically approve changes, or post findings to GitHub.
