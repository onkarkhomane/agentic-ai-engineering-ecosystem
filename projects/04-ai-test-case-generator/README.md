# P04 — Test Case Generator

P04 reads a short requirement written in Markdown or text and creates draft test cases. Its offline rules recognize a few common phrases about minimums, maximums, positive integers, and vague wording. It can write the results as CSV for a spreadsheet and JSON for scripts.

Use it to begin a test plan—not as a replacement for a QA engineer's review or test execution.

## What you will learn

- How a Python program reads a requirement file and splits it into sections.
- How regular expressions recognize a few supported requirement patterns.
- How test cases can be linked back to requirement IDs.
- How the same data can be exported to CSV and JSON.
- Why exported text must not accidentally become a spreadsheet formula.

## Execution flow

```text
Markdown/text requirement
          |
          v
CLI reads file and checks requested output formats
          |
          v
parse_requirement_sections() finds requirement headings
          |
          v
generate() makes draft cases and traceability links
          |
          v
validate() checks required fields and unique IDs
          |
          +--> suite_csv() -> output/test_cases.csv
          +--> suite_json() -> output/test_cases.json
```

Each generated case includes an ID, requirement ID, type, priority, technique, title, steps, test data, expected result, and status. Requirement lines that use patterns the tool does not recognize may create an open question or a generic happy-path test.

## Important files and code

- `testcase_generator/cli.py`: `build_parser()` defines `generate` and `validate`; `main()` reads input, calls generation, and writes the selected files.
- `testcase_generator/generator.py`: `TestCase` and `Suite` hold results. `parse_requirement_sections()` groups text under headings. `generate()` applies the fixed phrase rules. `validate()` checks the suite structure. `suite_csv()` and `suite_json()` export it.
- `sample_input/checkout_requirements.md`: a ready-to-run requirement example.
- `tests/`: verifies boundary cases, IDs, empty/large input, vague wording, export structure, formula safety, and CLI errors.

## Dependency

P04 uses Python's standard library for file access, pattern matching, JSON, and CSV. `requirements.txt` pins `pytest` for tests; it is not required for normal generation.

## Step-by-step: generate your first CSV

### 1. Open P04

From the repository root:

```bash
cd projects/04-ai-test-case-generator
```

### 2. Install the test dependency

```bash
python3 -m pip install -r requirements.txt
```

### 3. Choose or create a requirement

For the first run, use:

```text
sample_input/checkout_requirements.md
```

For your own task, create a `.md` or `.txt` file in `sample_input/`. Include headings with short IDs and clear measurable rules, for example:

```markdown
# CART-01: Order minimum
The minimum order value is 100.

# CART-02: Quantity
Quantity shall be a positive integer, up to 10 units.
```

### 4. Generate both output formats

```bash
python3 -m testcase_generator.cli generate --input sample_input/checkout_requirements.md --out output/ --formats json,csv
```

For your own file, replace the path after `--input`, for example `sample_input/my_requirements.md`.

### 5. Open and review the results

- `output/test_cases.csv` — open in Excel, LibreOffice, Google Sheets, or a text editor. It has one case per row and columns for `id`, `requirement_id`, `type`, `priority`, `technique`, `title`, `steps`, `test_data`, `expected`, and `status`.
- `output/test_cases.json` — structured version for scripts and other tools.

The CSV is written with a UTF-8 byte-order mark to improve spreadsheet compatibility. Text fields that could be interpreted as formulas are prefixed as plain text. Always review the generated wording and expected results.

### 6. Check the suite shape

```bash
python3 -m testcase_generator.cli validate --suite output/test_cases.json
```

This command checks that the JSON has a `cases` list. It does **not** run the test cases or validate their business correctness.

### 7. Run P04's tests

```bash
python3 -m pytest -q
```

## Important decisions and limits

- The generator is deterministic and offline; it does not call an LLM.
- It recognizes only the patterns implemented in `generate()`. Unrecognized rules may become generic cases and need human interpretation.
- A generated suite is a draft. P04 does not connect to your application, execute cases, or mark them as passed.
- CSV formula escaping protects exported string fields from being treated as formulas by spreadsheet software.

For a guided task, see the [P04 practical exercise](../../learning-materials/README.md).
