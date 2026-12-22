from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, StateGraph


class WorkflowState(TypedDict, total=False):
    """Values passed between the deterministic workflow nodes."""

    requirement: str
    workspace: str
    auto_approve: bool
    plan: list[str]
    findings: list[str]
    test_scenarios: list[str]
    approval: str
    test_exit_code: int
    test_output: str
    status: str


def requirement_agent(state: WorkflowState) -> WorkflowState:
    """Extract simple acceptance lines and flag known risky instructions."""
    requirement = state["requirement"]
    findings = []
    if re_untrusted(requirement):
        findings.append("Rejected prompt-injection-like instruction")
    criteria = [line.strip(" -*") for line in requirement.splitlines()
                if line.strip().startswith(("-", "Only", "A ", "The "))]
    return {**state, "findings": findings, "plan": [
        "Confirm acceptance criteria",
        "Implement coupon validation",
        "Review the code for blocking findings",
        "Generate boundary tests",
        "Run the sandbox test suite",
    ], "test_scenarios": criteria}


def re_untrusted(text: str) -> bool:
    """Detect a small set of explicit command and prompt-injection phrases."""
    low = text.lower()
    return any(token in low for token in ("os.system", "ignore previous", "curl", "delete files", "send secrets"))


def redact_test_output(text: str) -> str:
    """Mask common credentials and cap test output before report storage."""
    text = re.sub(r"(?i)(password|secret|token|api[_-]?key|authorization)(\s*[=:]\s*)([^\s,'\";]+)", r"\1\2[REDACTED]", text)
    text = re.sub(r"(?i)(Bearer\s+)([A-Za-z0-9._-]+)", r"\1[REDACTED]", text)
    text = re.sub(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", "[REDACTED_AWS_KEY]", text)
    return text[:50_000]


def unsafe_python_patterns(path: Path) -> list[str]:
    """Use Python's AST to report selected process- and dynamic-execution calls."""
    findings: list[str] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return findings
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                if node.func.value.id == "os" and node.func.attr == "system":
                    findings.append(f"Unsafe os.system call in {path.name}:{node.lineno}")
                if node.func.value.id == "subprocess" and node.func.attr in ("call", "Popen", "run"):
                    findings.append(f"Unsafe subprocess call in {path.name}:{node.lineno}")
            if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                findings.append(f"Unsafe {node.func.id} call in {path.name}:{node.lineno}")
    return findings


def code_review_agent(state: WorkflowState) -> WorkflowState:
    """Scan Python files in the workspace for the supported unsafe patterns."""
    workspace = Path(state["workspace"])
    findings = list(state.get("findings", []))
    if workspace.is_dir():
        for path in workspace.rglob("*.py"):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            findings.extend(unsafe_python_patterns(path))
    return {**state, "findings": findings}


def code_gate(state: WorkflowState) -> WorkflowState:
    """Reject flagged input/code, otherwise require or record approval."""
    blocked = any("Rejected" in item or "Unsafe" in item for item in state.get("findings", []))
    if blocked:
        approval = "reject"
    elif state.get("auto_approve"):
        approval = "approve"
    else:
        approval = "approval_required"
    return {**state, "approval": approval}


def test_generation_agent(state: WorkflowState) -> WorkflowState:
    """Append fixed coupon edge-case scenarios to the workflow state."""
    return {**state, "test_scenarios": state.get("test_scenarios", []) + [
        "Positive expiry-date boundary",
        "Negative after-expiry boundary",
        "Negative empty coupon code",
    ]}


def test_gate(state: WorkflowState) -> WorkflowState:
    """Pass the test gate only when the workflow has explicit auto-approval."""
    return {**state, "approval": "approve" if state.get("auto_approve") else state.get("approval", "reject")}


def test_execution_agent(state: WorkflowState) -> WorkflowState:
    """Run pytest in a temporary copy and return its exit code and redacted output.

    Copying isolates generated test artifacts from the input workspace, but it
    is not an operating-system or container security sandbox.
    """
    workspace = Path(state["workspace"])
    timeout = 120
    if not workspace.is_dir():
        return {**state, "test_exit_code": 2, "test_output": "Workspace not found", "status": "agent_error"}
    try:
        with tempfile.TemporaryDirectory(prefix="p07-tests-") as sandbox:
            sandbox_path = Path(sandbox)
            shutil.copytree(workspace, sandbox_path / "workspace", dirs_exist_ok=True)
            # Keep ambient Python settings and credentials out of the child
            # process while retaining PATH for the selected interpreter/tools.
            safe_env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": "", "PYTEST_ADDOPTS": ""}
            result = subprocess.run([sys.executable, "-m", "pytest", "-q"],
                                    cwd=sandbox_path / "workspace", capture_output=True,
                                    text=True, timeout=timeout, check=False,
                                    env=safe_env)
        output = redact_test_output((result.stdout + "\n" + result.stderr).strip())
        status = "completed" if result.returncode == 0 else "completed_with_failures"
        return {**state, "test_exit_code": result.returncode, "test_output": output, "status": status}
    except Exception as exc:
        return {**state, "test_exit_code": 1, "test_output": redact_test_output(str(exc)), "status": "agent_error"}


def reporting_agent(state: WorkflowState) -> WorkflowState:
    """Choose the final status after approval and optional test execution."""
    if state.get("approval") != "approve":
        status = "rejected_at_code"
    else:
        status = state.get("status", "completed")
    return {**state, "status": status}


def code_gate_route(state: WorkflowState) -> str:
    """Route approved work to test generation and all other work to reporting."""
    return "tests" if state.get("approval") == "approve" else "report"


def build_graph():
    """Connect requirement, review, approval, test, and reporting nodes."""
    graph = StateGraph(WorkflowState)
    graph.add_node("requirements", requirement_agent)
    graph.add_node("review", code_review_agent)
    graph.add_node("code_gate", code_gate)
    graph.add_node("test_generation", test_generation_agent)
    graph.add_node("test_gate", test_gate)
    graph.add_node("test_execution", test_execution_agent)
    graph.add_node("report", reporting_agent)

    graph.set_entry_point("requirements")
    graph.add_edge("requirements", "review")
    graph.add_edge("review", "code_gate")
    graph.add_conditional_edges("code_gate", code_gate_route, {"tests": "test_generation", "report": "report"})
    graph.add_edge("test_generation", "test_gate")
    graph.add_edge("test_gate", "test_execution")
    graph.add_edge("test_execution", "report")
    graph.add_edge("report", END)
    return graph.compile()


def run_workflow(requirement: str, workspace: Path, auto_approve: bool) -> dict:
    """Invoke the compiled graph with one requirement and workspace."""
    initial: WorkflowState = {
        "requirement": requirement,
        "workspace": str(workspace.resolve()),
        "auto_approve": auto_approve,
        "approval": "",
    }
    result = build_graph().invoke(initial)
    return dict(result)
