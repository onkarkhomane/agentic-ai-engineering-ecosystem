# P03 — Debugging and Root Cause Analysis Agent

P03 reads an error trace and optional log text. It extracts recognizable stack frames, redacts common sensitive values, matches a few known failure signatures, and produces investigation hypotheses with ways to confirm or rule them out.

It helps organize debugging evidence. It does **not** run the failing application or prove the root cause.

## What you will learn

- How text can be parsed with regular expressions.
- How a dataclass can represent stack frames and hypotheses.
- Why redaction should happen before data is included in reports.
- How file-size and output-path checks help keep local tools predictable.
- How to separate observed facts from possible explanations.

## Execution flow

```text
Trace text or trace file + optional log
                  |
                  v
CLI reads UTF-8 input under a size limit
                  |
                  v
analyze(): redact -> parse frames/error -> classify -> locate frame
                  |
                  v
Build hypotheses and list missing diagnostics
                  |
                  v
Write investigation.md and investigation.json
```

`parse_trace()` recognizes common Python and Java frame formats. `classify()` uses a fixed list of failure signatures. `locate_frame()` prefers a frame matching `--project-prefix`, then falls back to the deepest frame that does not look like a library. These are heuristics, not language-server analysis.

## Important files and code

- `debug_agent/cli.py`: `build_parser()` defines trace/text options. `main()` reads input, checks output placement, calls the analyzer, and writes reports.
- `debug_agent/analyzer.py`: `StackFrame`, `Hypothesis`, and `Investigation` hold results. `redact()`, `parse_trace()`, `classify()`, `locate_frame()`, and `missing_diagnostics()` prepare evidence; `analyze()` combines them.
- `sample_input/python_order_service.log`: supplied example trace/log material.
- `tests/`: verifies parsing, hypothesis status, redaction, malformed and oversized input, read-only behavior, and CLI outputs.

The `--source` option labels the source target and protects it from report output; P03 does not inspect source code to prove a cause.

## Dependency

Runtime code uses Python's standard library. `requirements.txt` pins `pytest` for tests; it is not needed to run the CLI.

## Run the sample

From the P03 directory:

```bash
python3 -m pip install -r requirements.txt
python3 -m debug_agent.cli analyze --trace sample_input/python_order_service.log --source sample_input --project-prefix app/ --out output/
```

Read `output/investigation.md` for observations, hypotheses, missing diagnostics, and redaction counts. `output/investigation.json` contains the same information in structured form.

To pass text directly instead of using a trace file:

```bash
python3 -m debug_agent.cli analyze --text "KeyError: 'sku'" --out output/text
```

If you independently verified hypothesis H1, you may record that user confirmation in a separate report:

```bash
python3 -m debug_agent.cli analyze --trace sample_input/python_order_service.log --source sample_input --project-prefix app/ --confirm-hypothesis H1 --out output/confirmed
```

This option labels H1 as user-confirmed; it does not perform verification for you.

Run the tests:

```bash
python3 -m pytest -q
```

## Important decisions and limits

- The input reader enforces a byte limit and rejects missing or non-UTF-8 files.
- Trace and log text is redacted before report evidence is created.
- Python/Java stack traces and a limited set of error signatures are recognized.
- A hypothesis confidence label is a fixed heuristic, not a measured probability.
- Input text is analyzed as data; commands found in a log are not executed.
- P03 uses deterministic offline rules and does not call a live AI provider or confirm root causes automatically.

See the [P03 practical exercise](../../learning-materials/README.md) to practice separating evidence from hypotheses.
