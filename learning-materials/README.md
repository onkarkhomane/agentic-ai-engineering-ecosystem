# Simple Learning and Interview Guide

This guide helps you learn the eight projects through small tasks. No live AI account or API key is needed.

## Which project should I start with?

- **New to testing:** P04 Test Case Generator
- **New to code review:** P02 Code Review Agent
- **New to browser testing:** P05 Browser Testing Agent
- **New to agents:** P07 Multi-Agent System
- **For developer planning:** P01 Development Assistant
- **For debugging:** P03 Debugging Agent
- **For release test planning:** P06 Regression Impact Agent
- **For team summaries:** P08 Team Productivity Agent

## Before you begin

Install Python 3.11 or newer and create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Enter the project folder, install its packages and run the sample command shown in that project README.

## Eight beginner exercises

1. **P01:** Run the sample requirement and inspect `analysis.md` without applying the patch.
2. **P02:** Review `sample_input/feature_login.diff` and open `review.md`.
3. **P03:** Analyze `sample_input/python_order_service.log` and read its hypotheses.
4. **P04:** Generate JSON and CSV tests from `sample_input/checkout_requirements.md`.
5. **P05:** Run the local login and todo browser scenario and open the screenshot.
6. **P06:** Analyze `sample_input/pricing_discount.diff` and explain the test scores.
7. **P07:** Run the coupon workflow and try the injected requirement rejection.
8. **P08:** Validate and summarize the local `sample_data/` JSON files.

Exact commands and challenge tasks are in the detailed sections below.

## Project interview questions

The following answers are based on real project behavior:

- **Why is P01 read-only?** It prepares a plan and patch for human review; it does not apply source changes.
- **Why does P02 avoid approval?** It gives advisory findings, not final approval.
- **How does P03 distinguish a cause?** It first shows a hypothesis; a person confirms H1 only after reproduction.
- **How does P04 create tests?** It reads common English phrases and boundary values without a live AI call.
- **What browser tool does P05 use?** Python Playwright with Chromium.
- **How does P06 choose tests?** It combines changed modules, test coverage fields, dependants and time budget rules.
- **How does P07 handle risky input?** It scans for unsafe patterns and routes rejected input to a stop state.
- **How does P08 avoid invented metrics?** It calculates only from supplied JSON records and warns about missing fields.

## Practical challenge scenarios

### Scenario 1: Review and debug

Run P02 on `feature_login.diff`, then run P03 on a matching failure trace. Compare static findings with evidence from the trace.

### Scenario 2: Plan and test a change

Run P01, P04 and P06 for the same checkout or pricing change. Keep P01 patch review, P04 test drafts and P06 impact report separate; this ecosystem does not automatically join the files.

### Scenario 3: Browser and release review

Run P05 on the local page and P08 on the supplied team data. P07 can separately show approval and rejection handling.

## Important truth about live AI

No P01-P08 project makes a real live AI provider call in this repository. `.env.example` files may show provider settings, but the verified examples are offline deterministic runs.
