# P05 — Browser Testing Agent

P05 reads a JSON scenario and performs its supported steps in a real Chromium browser through Playwright. The included demo starts a small local login-and-todo page, so you can see browser automation without connecting to an external site.

## What you will learn

- How a JSON file can describe browser actions.
- How Playwright locates elements and performs user-like actions.
- How assertions check visible page behavior.
- Why navigation is restricted to an allowlist.
- How a browser run records step status, time, failures, and screenshots.

## Execution flow

```text
JSON scenario
     |
     v
load_scenario() checks structure, actions, and size
     |
     v
validate_hosts() checks every navigation destination
     |
     v
run_scenario() starts Chromium and performs actions in order
     |
     v
Stop on first failed step; record a failure screenshot if possible
     |
     v
Write execution.md, execution.json, and requested screenshots
```

In the sample, `--demo` starts the local server from `demo_app/server.py`. The scenario fills the login form, adds a todo, checks the visible text, captures a screenshot, logs out, and checks that the login control is visible again.

## Important files and code

- `browser_agent/cli.py`: `build_parser()` defines `run` and `validate`; `main()` optionally starts the demo, calls the runner, and writes reports.
- `browser_agent/runner.py`: `load_scenario()` validates JSON; `validate_hosts()` restricts navigation; `run_scenario()` maps supported actions to Playwright calls and records `StepResult` values in an `ExecutionReport`.
- `demo_app/server.py`: serves the local example page on loopback.
- `sample_input/login_todo.json`: the 11-step scenario, including selectors and expected text.
- `tests/`: checks scenario validation, host restrictions, redaction, CLI behavior, and a real local Chromium run.

## Dependencies and prerequisites

- `playwright` provides the synchronous Python browser-control API used by `runner.py`.
- `pytest` runs the automated tests.
- Chromium is a separate browser download; installing the Python package alone is not enough for the browser demo.

Install the packages and browser from the P05 directory:

```bash
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

## Run the sample, step by step

### 1. Check the scenario

```bash
python3 -m browser_agent.cli validate --scenario sample_input/login_todo.json
```

The command reports the number of steps if the JSON is valid. It does not open a browser.

### 2. Set the sample password

The local demo accepts `standard_user` with the sample password `secret123`. The password is passed through an environment variable rather than stored in the scenario.

macOS/Linux:

```bash
TEST_PASSWORD=secret123 python3 -m browser_agent.cli run --scenario sample_input/login_todo.json --demo --out output/
```

PowerShell:

```powershell
$env:TEST_PASSWORD = "secret123"
python -m browser_agent.cli run --scenario sample_input/login_todo.json --demo --out output/
```

### 3. Read the result

- `output/execution.md` lists each step, status, duration, and detail.
- `output/execution.json` contains the structured execution result.
- `output/todo-added.png` is captured at the scenario's screenshot step.
- If an action fails, the runner stops and attempts to capture `failure-step-N.png`.

An action failure returns exit code `1`; invalid scenario input returns `2`. Keep the `output/` directory outside the project source you are testing.

### 4. Run the tests

```bash
python3 -m pytest -q
```

The browser integration test needs Playwright and an installed Chromium browser. It starts the included local server and runs in headless mode.

## Scenario actions and safety checks

Supported actions are `navigate`, `click`, `fill`, `select`, `validate_text`, `validate_visible`, and `screenshot`. Scenarios are limited to 25 steps and 100 KB. Navigation is restricted by default to `127.0.0.1` and `localhost`; a scenario cannot grant itself access to another host. Each step's timeout is bounded.

## Limits

- The verified demonstration covers the included local page, not arbitrary websites or all browser engines.
- P05 follows explicit selectors and actions; it does not invent a test flow.
- Browser behavior depends on the local operating system, Playwright package, and installed Chromium.
- Reports redact common credential patterns, but users should still avoid putting sensitive information into scenarios.
- P05 uses no live AI provider; this is deterministic scenario execution, not LLM-based test generation.

See the [P05 practical exercise](../../learning-materials/README.md) to try the local flow.
