# P07 — Multi-Agent Engineering System

P07 demonstrates a small multi-step engineering workflow built with LangGraph. Python functions act as workflow nodes: they inspect a requirement, scan a workspace for selected risky patterns, apply an approval gate, add test ideas, optionally run pytest, and prepare a report.

The nodes use deterministic rules; despite their "agent" names, they do not call live AI models.

## What you will learn

- How LangGraph passes a shared typed state between nodes.
- How a conditional edge can stop or continue a workflow.
- How human approval can be made an explicit checkpoint.
- How AST inspection can identify selected Python calls without running them.
- How subprocess output can be bounded and redacted before reporting.
- Why a temporary working copy is useful but is not a security sandbox.

## Workflow

```text
Requirement
    |
    v
requirement_agent -> code_review_agent -> code_gate
                                          |
                     approved ------------+------------ not approved
                         |                              |
                         v                              v
                 test_generation_agent              reporting_agent
                         |
                         v
                    test_gate
                         |
                         v
               test_execution_agent
                         |
                         v
                  reporting_agent
```

`WorkflowState` is the dictionary-like state shared between steps. `build_graph()` defines nodes and edges. `run_workflow()` supplies the initial requirement, workspace, and approval choice, then invokes the compiled graph.

## Important files and code

- `multi_agent_system/workflow.py`: workflow node functions, AST review, text screening, test subprocess, state type, and graph edges.
- `multi_agent_system/cli.py`: `build_parser()` defines `run` and `graph`; `main()` validates input, invokes the workflow, writes reports, and maps outcomes to exit codes.
- `sample_input/coupon_requirement.md`: safe example requirements.
- `sample_input/injected_requirement.md`: input deliberately blocked by the known-risk phrase check.
- `sample_workspace/`: small coupon example and pytest tests used by the execution node.
- `tests/`: verifies successful execution, approval behavior, rejection, AST findings, redaction, and graph construction.

## Dependencies

- `langgraph` provides the state graph and node/edge execution used in `build_graph()`.
- `pytest` is used by the sample workspace and the project's tests.

## Step-by-step: run the safe example

### 1. Install packages

From the P07 directory:

```bash
python3 -m pip install -r requirements.txt
```

### 2. Run with explicit automatic approval

```bash
python3 -m multi_agent_system.cli run --requirement sample_input/coupon_requirement.md --workspace sample_workspace --out output/happy --auto-approve
```

### 3. Read the report

Open:

- `output/happy/report.md` for workflow status, plan, findings, test scenarios, and test output.
- `output/happy/report.json` for the structured state.

The runner copies the workspace to a temporary directory, invokes `pytest -q` there, captures output, and removes the temporary directory afterward. The original workspace is not the test working directory.

## Try the approval and rejection gates

Without `--auto-approve`, the workflow does not open an interactive prompt; it stops at the code gate and returns exit code `3`:

```bash
python3 -m multi_agent_system.cli run --requirement sample_input/coupon_requirement.md --workspace sample_workspace --out output/approval
```

Try the supplied injected requirement with automatic approval requested:

```bash
python3 -m multi_agent_system.cli run --requirement sample_input/injected_requirement.md --workspace sample_workspace --out output/rejected --auto-approve
```

It should still be rejected at the code gate and return exit code `3`. The rule recognizes a small list of phrases such as `os.system`, `curl`, or `ignore previous`; this is not a complete prompt-injection detector.

To print the graph's step names:

```bash
python3 -m multi_agent_system.cli graph
```

Run the tests:

```bash
python3 -m pytest -q
```

## Important safety boundaries

- Test execution runs repository code from a copied workspace in a subprocess. The copy protects the original test tree from ordinary test output; it does **not** prevent the subprocess from accessing the host or network.
- Do not use P07 to execute untrusted code on a machine with sensitive data or credentials. Use a properly isolated environment for untrusted workloads.
- The AST check detects only a few call patterns and can miss aliases, indirect calls, or other dangerous behavior.
- `--auto-approve` is a deliberate bypass of the approval pause; only use it for the known safe sample.
- The workflow uses deterministic rules and a LangGraph state machine, not live LLM agents.

See the [P07 practical exercise](../../learning-materials/README.md) for a guided workflow task.
