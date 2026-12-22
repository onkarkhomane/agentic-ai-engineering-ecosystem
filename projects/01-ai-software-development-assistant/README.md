# P01 — Software Development Assistant

P01 is a local practice tool for turning a short requirement into a review package. It ranks likely relevant files, highlights visible open questions, suggests a small implementation plan and tests, and may create a draft patch for the included pricing example. It does **not** edit the source or run the suggested tests.

## What you will learn

- How `argparse` turns terminal options into program inputs.
- How `Path` is used to read and inspect local files.
- How regular expressions and word matching can support simple offline analysis.
- How a `dataclass` groups related report values.
- Why a proposed change needs human review before it is applied.

## Execution flow

```text
Requirement + source folder
          |
          v
CLI validates paths and protects the source tree
          |
          v
analyze() checks inputs and gathers findings
          |
          +--> scan_source() ranks relevant files
          +--> find_open_questions() marks uncertainty
          +--> make_plan() and make_patch() prepare suggestions
          |
          v
Markdown, JSON, and unified-diff files
```

`scan_source()` uses word matches in paths and file text. It skips likely secret files and unsupported or unreadable files. `make_patch()` only recognizes the small `pricing.py` example pattern; the returned patch is a proposal, not an automatic edit.

## Important files and code

- `dev_assistant/cli.py`: `build_parser()` defines `analyze` and `scan`; `main()` validates input, calls analysis, and writes output files.
- `dev_assistant/analyzer.py`: `AnalysisReport` and `ScoredFile` hold results. `analyze()` coordinates input checks and analysis. `report_markdown()` and `report_json()` format the results.
- `sample_input/requirement.md`: sample work request.
- `sample_project/pricing.py`: small source tree used by the sample.
- `tests/`: verifies read-only behavior, secret-file exclusion, open-question detection, suggested boundary cases, report creation, and output-path protection.

## Dependency

The CLI uses Python's standard library. The only listed package is `pytest`, used to run the tests; it is not required for normal analysis.

## Run the sample

From the P01 directory:

```bash
python3 -m pip install -r requirements.txt
python3 -m dev_assistant.cli analyze --requirement sample_input/requirement.md --source sample_project --out output/
```

The command prints the path to `output/analysis.md`. The output folder contains:

- `analysis.md` — readable questions, selected files, plan, patch, test suggestions, and risks.
- `analysis.json` — the same report in structured form.
- `proposed_changes.patch` — draft unified diff, possibly empty when the sample pattern is not recognized.

To print file relevance scores without writing a report:

```bash
python3 -m dev_assistant.cli scan --requirement sample_input/requirement.md --source sample_project
```

Run the tests:

```bash
python3 -m pytest -q
```

## Important decisions and limits

- The source is read-only. The CLI rejects an output directory inside the source folder.
- Secret-like file names are skipped during source scanning.
- Relevance scoring and open-question detection are simple text rules; they do not understand code semantics.
- The pricing patch template is a narrow educational example, not a general code generator.
- P01 uses deterministic offline logic. It does not call a live AI provider, modify files, compile a patch, or run generated tests.

Try the [P01 practical exercise](../../learning-materials/README.md) to use the sample requirement and review its generated files.
