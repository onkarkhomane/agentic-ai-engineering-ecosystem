# P08 — Engineering Team Productivity Agent

P08 reads four local JSON snapshot files—pull requests, commits, CI runs, and tickets—and creates a compact sprint or daily summary. It counts supplied records, calculates CI pass rate, lists open blockers, and suggests a few follow-up actions from fixed rules.

It does not connect to GitHub, Jira, or a CI service. The report describes the JSON data you provide, not a complete view of a real engineering team's work.

## What you will learn

- How to load and validate local JSON data.
- How to calculate summary metrics from lists of records.
- How optional date filters affect daily reporting.
- How to include warnings when a snapshot is incomplete.
- How one report can be written as Markdown and JSON.

## Execution flow

```text
sample_data/ or your own snapshot directory
     |
     v
load_json_list() reads prs, commits, ci, and tickets JSON
     |
     v
validate() reports missing files and selected fields
     |
     v
analyze() calculates counts, rates, blockers, and recommendations
     |
     v
write_report() creates Markdown and/or JSON output
```

In daily mode, the requested date filters PR, commit, and CI records. Ticket totals and blockers remain based on all tickets in the supplied snapshot. Blocker age uses a fixed reference date (`2026-12-10`) so the sample output is repeatable.

## Important files and code

- `team_productivity_agent/cli.py`: `build_parser()` defines `validate`, `sprint`, and `daily`; `main()` validates input and calls `write_report()`.
- `team_productivity_agent/analyzer.py`: `ProductivityReport` stores metrics. `load_json_list()` reads each file, `validate()` checks required snapshot files and selected fields, and `analyze()` calculates report values.
- `sample_data/prs.json`, `commits.json`, `ci.json`, and `tickets.json`: local example data.
- `tests/`: verifies summary metrics, daily filtering, data validation, invalid JSON, and CLI report creation.

## Dependency

P08 uses Python's standard library for JSON, dates, and report text. `pytest` is the only listed dependency and is used to run tests; it is not required for the CLI. The previously listed Jinja2 package was unused and has been removed.

## Step-by-step: create your first sprint report

### 1. Open P08

From the repository root:

```bash
cd projects/08-engineering-team-productivity-agent
```

### 2. Install the test dependency

```bash
python3 -m pip install -r requirements.txt
```

### 3. Check the sample data

The `sample_data/` directory must contain these files, each as a JSON list:

- `prs.json` — pull request records.
- `commits.json` — commit records.
- `ci.json` — CI run records.
- `tickets.json` — ticket records.

You can use the examples as a template. Keep the structure as a list of JSON objects and avoid including credentials or private personal data.

### 4. Validate the four files

```bash
python3 -m team_productivity_agent.cli validate --data sample_data
```

The command reports the record count and any selected missing-field warnings. Warnings do not currently make the command fail.

### 5. Generate a sprint report

```bash
python3 -m team_productivity_agent.cli sprint --data sample_data --out output/
```

Open:

- `output/sprint-summary.md` for a readable summary.
- `output/sprint-summary.json` for structured metrics and lists.

### 6. Generate a daily report

```bash
python3 -m team_productivity_agent.cli daily --date 2026-12-10 --data sample_data --out output/
```

Daily output is named `daily-summary.md` and `daily-summary.json`. The date should match the date format in the snapshot records (`YYYY-MM-DD`).

### 7. Run the tests

```bash
python3 -m pytest -q
```

## How to read the report

The summary includes PR, commit, and CI counts; CI pass rate; open ticket and blocker counts; recommendations; blocker details and age; and data-quality warnings. A CI pass rate of `0.0` means there were no CI records in the filtered date range, not necessarily that every build failed.

## Important limits

- P08 only reads local snapshots; it does not fetch or synchronize platform data.
- Metrics depend on the accuracy and completeness of the JSON records.
- Daily filtering applies to PRs, commits, and CI, but not ticket totals.
- Blocker age uses a fixed sample reference date and is not a live "age as of now" calculation.
- The output is a team-planning summary, not an individual performance measure.
- P08 uses deterministic calculations and does not call a live AI provider.

See the [P08 practical exercise](../../learning-materials/README.md) to create and inspect a report.
