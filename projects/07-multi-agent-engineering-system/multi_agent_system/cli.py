from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .workflow import run_workflow, redact_test_output


def build_parser() -> argparse.ArgumentParser:
    """Define the workflow run command and a simple graph overview command."""
    parser = argparse.ArgumentParser(prog="multi_agent_system")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run")
    run.add_argument("--requirement", required=True, type=Path)
    run.add_argument("--workspace", required=True, type=Path)
    run.add_argument("--out", required=True, type=Path)
    run.add_argument("--auto-approve", action="store_true")

    sub.add_parser("graph")
    return parser


def report_markdown(result: dict) -> str:
    """Render the final workflow state as a readable report."""
    finding_lines = [f"- {item}" for item in result.get("findings", [])] if result.get("findings") else ["- None"]
    lines = [
        "# Multi-Agent Engineering Workflow Report",
        "",
        f"- Status: {result.get('status')}",
        f"- Code gate: {result.get('approval')}",
        f"- Test exit code: {result.get('test_exit_code', 'not run')}",
        "",
        "## Plan",
        *[f"- {item}" for item in result.get("plan", [])],
        "",
        "## Findings",
        *finding_lines,
        "",
        "## Test scenarios",
        *[f"- {item}" for item in result.get("test_scenarios", [])],
    ]
    if result.get("test_output"):
        lines += ["", "## Test output", "```text", redact_test_output(result["test_output"]), "```"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Run the graph, write reports, and return a workflow-specific exit code."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "graph":
            print("requirements -> review -> code_gate -> test_generation -> test_gate -> test_execution -> report")
            return 0
        if not args.requirement.is_file():
            raise ValueError(f"Requirement file not found: {args.requirement}")
        if not args.workspace.is_dir():
            raise ValueError(f"Workspace not found: {args.workspace}")
        requirement = args.requirement.read_text(encoding="utf-8")
        if not requirement.strip():
            raise ValueError("Requirement is empty")
        result = run_workflow(requirement, args.workspace.resolve(), args.auto_approve)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "report.md").write_text(report_markdown(result), encoding="utf-8")
        sanitized = dict(result)
        if sanitized.get("test_output"):
            sanitized["test_output"] = redact_test_output(sanitized["test_output"])
        (args.out / "report.json").write_text(json.dumps(sanitized, indent=2) + "\n", encoding="utf-8")
        print(f"Workflow status: {result['status']}")
        if result["status"] == "rejected_at_code":
            return 3
        if result.get("test_exit_code", 0) != 0:
            return 1
        return 0
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
