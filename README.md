# Agentic AI Engineering Ecosystem

## Learn practical AI-assisted software engineering—one project at a time

An educational companion to *Agentic AI for Software Developers and Software QA* by **Onkar Khomane**.

This repository brings together eight small, runnable projects for developers, QA engineers, SDETs, and engineering leads. Explore how agent-style workflows can support software planning, code review, debugging, test design, browser checks, regression analysis, multi-step coordination, and engineering reports.

**Start with a real task. Run a local workflow. Inspect the result. Learn what the system did—and where a person still needs to decide.**

> **Release status:** Educational, executable, offline-verified MVP ecosystem. The examples use local rules and supplied data. Live AI-provider calls are **NOT TESTED_LIVE**. This ecosystem is **not production-ready**.

## Why use this ecosystem?

- **Learn by doing:** Each project includes code, sample inputs, instructions, and tests.
- **See the whole workflow:** Follow tasks from requirements and source changes through review, tests, and reports.
- **Get inspectable results:** Projects write files such as Markdown reports, JSON findings, CSV test cases, patches, and browser screenshots.
- **Practice safely offline:** Included demonstrations run locally and do not require an AI API key.
- **Understand human oversight:** Review proposed changes and generated test ideas instead of treating them as automatically correct.
- **Build interview confidence:** Use the hands-on exercises and project-grounded questions to explain actual design choices and limitations.

The projects are useful for self-study, classroom demonstrations, team learning sessions, and interview preparation. They are practice implementations, not replacements for a production code-review, test, or engineering platform.

## Explore the eight projects

| Project | What you can do | Example output | Tests recorded |
|---|---|---|---:|
| [P01 — Software Development Assistant](projects/01-ai-software-development-assistant/README.md) | Give it a requirement and source folder; inspect a proposed plan and patch without automatically changing your source. | Markdown and JSON analysis, patch text | 11 |
| [P02 — Intelligent Code Review](projects/02-intelligent-code-review-agent/README.md) | Review a source folder or unified diff for supported bug, quality, and security patterns. | Review report and structured findings | 13 |
| [P03 — Debugging and Root Cause Analysis](projects/03-ai-debugging-agent/README.md) | Provide an error, stack trace, or failing-test details; inspect observations and possible causes. | Debugging report with hypotheses | 13 |
| [P04 — Test Case Generator](projects/04-ai-test-case-generator/README.md) | Turn a Markdown requirement into draft test cases that you can review in a spreadsheet or script. | CSV and JSON test cases | 9 |
| [P05 — Browser Testing](projects/05-ai-browser-testing-agent/README.md) | Run a defined browser scenario against the included local demo and inspect its checks. | Execution report and screenshot | 13 |
| [P06 — Regression Impact Analysis](projects/06-intelligent-regression-impact-agent/README.md) | Compare a code change with a supplied test catalog and see which tests appear relevant. | Markdown and JSON impact report | 12 |
| [P07 — Multi-Agent Engineering System](projects/07-multi-agent-engineering-system/README.md) | Run a bounded workflow that coordinates requirement review, code review, approval, test generation, and test execution. | Workflow report and test output | 12 |
| [P08 — Engineering Team Productivity](projects/08-engineering-team-productivity-agent/README.md) | Summarize supplied pull request, commit, CI, and ticket snapshots. | Sprint or daily report in Markdown and JSON | 7 |

Test counts above are the recorded per-project counts at the T018 verification point. They are project tests, not a guarantee of production behavior.

## How the projects fit together

Each project can be used on its own. For a guided learning path, follow a change through several projects:

1. **Describe the task** and use P01 to inspect a proposed plan and patch.
2. **Review the change** with P02 and record any issues it reports.
3. **Investigate a failure** with P03, separating observed facts from possible explanations.
4. **Add test ideas** with P04, then review the generated CSV or JSON.
5. **Check a user flow** with P05 using its supported local browser scenario.
6. **Select relevant existing tests** with P06 using a supplied diff and test catalog.
7. **Try the bounded workflow** in P07 to see how its implemented steps are coordinated.
8. **Summarize sample engineering activity** with P08 using local JSON snapshots.

This is a learning sequence, not a claim that all eight projects automatically call one another. Use each README to see what the project actually accepts and runs.

## Get started

### 1. Check prerequisites

You need:

- Python 3.11 or newer.
- A terminal: Terminal on macOS/Linux or PowerShell on Windows.
- Internet access to install the selected project's Python packages.
- For P05 browser demonstrations, Playwright and its Chromium browser.

Check your Python version:

```bash
python3 --version
```

### 2. Choose a project

For a quick first result, try P04, the test case generator:

```bash
cd projects/04-ai-test-case-generator
python3 -m pip install -r requirements.txt
```

### 3. Use the included requirement or add your own

Start with `sample_input/checkout_requirements.md`. To use your own task, create a Markdown requirements file under `sample_input/`, for example `sample_input/my_requirements.md`.

### 4. Generate CSV and JSON test cases

From the P04 directory, run:

```bash
python3 -m testcase_generator.cli generate --input sample_input/my_requirements.md --out output/ --formats json,csv
```

Open:

- `output/test_cases.csv` in a spreadsheet application or text editor.
- `output/test_cases.json` for structured data.

The CSV contains one row per generated test case, with fields such as the test ID, requirement ID, test type, priority, title, steps, test data, and expected result. The cases are drafts: review them and adapt them to your application.

Validate the generated suite and run P04's tests:

```bash
python3 -m testcase_generator.cli validate --suite output/test_cases.json
python3 -m pytest -q
```

### 5. Try another project

Every project has its own beginner guide, setup steps, input locations, commands, output paths, and limitations:

- [P01 README](projects/01-ai-software-development-assistant/README.md)
- [P02 README](projects/02-intelligent-code-review-agent/README.md)
- [P03 README](projects/03-ai-debugging-agent/README.md)
- [P04 README](projects/04-ai-test-case-generator/README.md)
- [P05 README](projects/05-ai-browser-testing-agent/README.md)
- [P06 README](projects/06-intelligent-regression-impact-agent/README.md)
- [P07 README](projects/07-multi-agent-engineering-system/README.md)
- [P08 README](projects/08-engineering-team-productivity-agent/README.md)

Install dependencies from the selected project's `requirements.txt`; the projects keep their dependencies separate. Run commands from that project's directory unless its README says otherwise.

## Run the project tests

Run a project's tests from its directory:

```bash
python3 -m pytest -q
```

The recorded T018 verification was **90 passing tests across P01–P08**:

| Project | P01 | P02 | P03 | P04 | P05 | P06 | P07 | P08 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tests passed | 11 | 13 | 13 | 9 | 13 | 12 | 12 | 7 | **90** |

The P05 local Chromium demonstration separately passed **11/11 recorded steps** and captured a screenshot. That result demonstrates the documented local scenario only; it is not evidence of broad browser or production coverage.

## Learn and practise

The [learning materials guide](learning-materials/README.md) includes:

- Eight hands-on exercises, one for each project.
- 24 interview questions with concise, implementation-grounded answers.
- Three multi-project challenge scenarios.

Exercises are based on the capabilities in this repository. Where a scenario requires manual coordination or uses simulated data, the learning materials identify that distinction.

## Features and boundaries

### What is implemented

- Local command-line workflows for all eight projects.
- Project-specific sample inputs and output formats.
- Rule-based analysis and reporting for the supported offline MVP workflows.
- A bounded, approval-aware P07 workflow.
- A local P05 browser scenario using Playwright and Chromium.
- Unit tests and beginner-oriented project instructions.

### What is not established

- **Live AI reasoning:** No successful live AI-provider call has been verified. The included offline behavior does not establish that an LLM integration works.
- **Production readiness:** These examples do not establish production-grade security, reliability, scalability, or operational support.
- **Automatic end-to-end integration:** The projects are independently runnable; the learning sequence does not mean they are all wired together as one automatic pipeline.
- **Complete analysis:** Static review, debugging hypotheses, generated tests, and regression recommendations can be incomplete or incorrect. Human review remains necessary.
- **External platform synchronization:** P08 uses supplied local JSON snapshots; it does not automatically fetch GitHub, Jira, or CI data.
- **Full application browser coverage:** P05's verified demo is a local scenario, not general-purpose testing for arbitrary websites.
- **Dependency vulnerability assurance:** `pip check` found no broken requirements in the recorded audit, but no dependency vulnerability scanner was available. No vulnerability scan is claimed.

For project-specific details, read the corresponding project README before using its inputs or interpreting its outputs.

## Safe and responsible use

- Use sample or non-sensitive data when learning.
- Inspect generated reports before sharing them; reports may contain input details.
- Treat analysis and generated test cases as suggestions, not proof.
- Review proposed patches yourself; P01 does not automatically apply them.
- Do not use P07's test execution as an operating-system or container security sandbox.
- Keep credentials out of sample files and reports.

## Release classification

**Educational, executable, offline-verified MVP ecosystem. Not production-ready and not live-provider-ready.**

The 90 passing tests and P05 browser result are historical verification evidence for the recorded repository state. They do not certify every possible input, platform, or deployment.

## Repository contents

- `projects/` — P01–P08 implementations, sample inputs, tests, and individual guides.
- `learning-materials/` — practical exercises and interview preparation.
- `.github/agents/`, `.github/prompts/`, and `.github/instructions/` — existing Copilot workflow materials.
- `audit/` — verification history, handbook consistency findings, and release limitations.
- `orchestration/` — task registry and progress records.

## About

Created by **Onkar Khomane** as an educational companion to *Agentic AI for Software Developers and Software QA*. Use the projects to explore practical engineering workflows, verify each result locally, and build your own understanding step by step.
