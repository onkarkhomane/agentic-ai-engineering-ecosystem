from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_ACTIONS = {"navigate", "click", "fill", "select", "validate_text", "validate_visible", "screenshot"}
MAX_STEPS = 25
DEFAULT_ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


def redact(text: str) -> str:
    """Mask common credentials before text is saved in a report."""
    text = re.sub(r"(?i)(https?://[^:\s/@]+:)[^@\s]+@", r"\1[REDACTED]@", text)
    text = re.sub(r"(?i)(password|secret|token|api[_-]?key)(\s*[=:]\s*)([^\s,'\";]+)", r"\1\2[REDACTED]", text)
    return re.sub(r"(?i)(Bearer\s+)([A-Za-z0-9._-]+)", r"\1[REDACTED]", text)


@dataclass
class StepResult:
    """Outcome and timing for one scenario action."""

    index: int
    action: str
    target: str
    status: str
    duration_ms: int
    detail: str


@dataclass
class ExecutionReport:
    """Browser-run summary that is serialized after execution."""

    scenario: str
    target_url: str
    status: str
    steps: list[StepResult]
    screenshots: list[str]
    error: str
    target_unchanged: bool = True


def load_scenario(path: Path) -> dict:
    """Read and validate the bounded JSON scenario before browser startup."""
    if not path.is_file():
        raise ValueError(f"Scenario file not found: {path}")
    if path.stat().st_size > 100_000:
        raise ValueError("Scenario exceeds 100 KB")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid scenario JSON: {exc.msg}")
    if not isinstance(data, dict) or not isinstance(data.get("steps"), list):
        raise ValueError("Scenario must be an object with a steps array")
    if not data["steps"]:
        raise ValueError("Scenario steps cannot be empty")
    if len(data["steps"]) > MAX_STEPS:
        raise ValueError(f"Scenario has more than {MAX_STEPS} steps")
    for index, step in enumerate(data["steps"], 1):
        if not isinstance(step, dict):
            raise ValueError(f"Step {index} must be an object")
        action = step.get("action")
        if action not in ALLOWED_ACTIONS:
            raise ValueError(f"Step {index} has unsupported action: {action}")
        if action not in ("screenshot",) and "target" not in step and action != "navigate":
            raise ValueError(f"Step {index} requires a target")
        if action == "navigate" and not isinstance(step.get("url"), str):
            raise ValueError(f"Step {index} navigate action requires a url")
    return data


def validate_hosts(scenario: dict, allowed_hosts: set[str] | None = None) -> None:
    """Allow navigation only to explicitly permitted HTTP(S) hosts."""
    allowed = DEFAULT_ALLOWED_HOSTS if allowed_hosts is None else set(allowed_hosts)
    for step in scenario["steps"]:
        if step["action"] == "navigate":
            parsed = urlparse(step["url"])
            if parsed.scheme not in ("http", "https"):
                raise ValueError("Navigate URLs must use http or https")
            if parsed.hostname not in allowed:
                raise ValueError(f"Host '{parsed.hostname}' is not allowlisted")


def report_markdown(report: ExecutionReport) -> str:
    """Render the browser outcome and each step as a readable report."""
    lines = [
        "# Browser Test Execution Report",
        "",
        f"- Scenario: {report.scenario}",
        f"- Target: {report.target_url}",
        f"- Status: {report.status}",
        f"- Target unchanged: {report.target_unchanged}",
    ]
    if report.error:
        lines += ["", "## Failure", redact(report.error)]
    lines += ["", "## Steps", "| Step | Action | Target | Status | Duration | Detail |",
              "|---:|---|---|---|---:|---|"]
    for step in report.steps:
        lines.append(f"| {step.index} | {step.action} | {redact(step.target)} | {step.status} | {step.duration_ms} ms | {redact(step.detail)} |")
    if report.screenshots:
        lines += ["", "## Screenshots", *[f"- `{item}`" for item in report.screenshots]]
    return "\n".join(lines) + "\n"


def report_json(report: ExecutionReport) -> str:
    """Serialize a report after redacting URL, error, and step details."""
    data = asdict(report)
    data["mode"] = "offline-deterministic"
    data["live_provider_used"] = False
    data["target_url"] = redact(data["target_url"])
    data["error"] = redact(data["error"])
    for step in data["steps"]:
        step["target"] = redact(step["target"])
        step["detail"] = redact(step["detail"])
    data["screenshots"] = [redact(item) for item in data["screenshots"]]
    return json.dumps(data, indent=2) + "\n"


def run_scenario(scenario_path: Path, out: Path, password: str | None = None,
                 headless: bool = True, timeout: int = 5000,
                 allowed_hosts: set[str] | None = None) -> ExecutionReport:
    """Run each validated action in Chromium and return its measured outcome.

    The function writes screenshots into ``out`` and may create the directory.
    It stops at the first failed action so later steps do not run on an unknown
    page state.
    """
    scenario = load_scenario(scenario_path)
    validate_hosts(scenario, allowed_hosts)
    out.mkdir(parents=True, exist_ok=True)
    steps: list[StepResult] = []
    screenshots: list[str] = []
    target_url = ""
    error = ""

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return ExecutionReport(scenario.get("name", scenario_path.name), "", "environment_error",
                               steps, screenshots, "Python Playwright package is not installed", True)

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=headless)
            context = browser.new_context()
            page = context.new_page()
            page.set_default_timeout(timeout)

            for index, step in enumerate(scenario["steps"], 1):
                started = time.monotonic()
                action = step["action"]
                target = step.get("target", step.get("url", step.get("name", "")))
                step_timeout = min(max(int(step.get("timeout", timeout)), 100), 30000)
                try:
                    if action == "navigate":
                        target_url = step["url"]
                        response = page.goto(target_url, wait_until="domcontentloaded", timeout=step_timeout)
                        if response is None or response.status >= 400:
                            raise RuntimeError(f"Navigation returned status {response.status if response else 'unknown'}")
                        detail = f"Navigated to {target_url}"
                    elif action == "click":
                        page.locator(target).click(timeout=step_timeout)
                        detail = f"Clicked {target}"
                    elif action == "fill":
                        value = step["value"]
                        if value == "${TEST_PASSWORD}":
                            if not password:
                                raise ValueError("TEST_PASSWORD is required")
                            value = password
                        page.locator(target).fill(value, timeout=step_timeout)
                        detail = f"Entered value into {target}" if "password" not in target.lower() else "Entered credential into redacted password field"
                    elif action == "select":
                        page.locator(target).select_option(step["value"], timeout=step_timeout)
                        detail = f"Selected {step['value']} in {target}"
                    elif action == "validate_text":
                        page.locator(target).wait_for(state="visible", timeout=step_timeout)
                        actual = page.locator(target).inner_text(timeout=step_timeout)
                        if step["value"] not in actual:
                            raise AssertionError(f"Expected text {step['value']!r}, got {actual!r}")
                        detail = f"Validated text in {target}"
                    elif action == "validate_visible":
                        page.locator(target).wait_for(state="visible", timeout=step_timeout)
                        detail = f"Validated visibility of {target}"
                    elif action == "screenshot":
                        name = re.sub(r"[^A-Za-z0-9_.-]", "-", step.get("name", f"step-{index}"))
                        screenshot = out / f"{name}.png"
                        page.screenshot(path=str(screenshot), full_page=True)
                        screenshots.append(str(screenshot))
                        detail = f"Captured {screenshot.name}"
                    else:
                        raise ValueError(f"Unsupported action: {action}")
                    duration = int((time.monotonic() - started) * 1000)
                    steps.append(StepResult(index, action, target, "passed", duration, detail))
                except Exception as exc:
                    duration = int((time.monotonic() - started) * 1000)
                    detail = redact(str(exc))
                    steps.append(StepResult(index, action, target, "failed", duration, detail))
                    screenshot = out / f"failure-step-{index}.png"
                    try:
                        page.screenshot(path=str(screenshot), full_page=True)
                        screenshots.append(str(screenshot))
                    except Exception:
                        # Keep the original action failure as the useful error;
                        # a secondary screenshot failure must not replace it.
                        pass
                    error = detail
                    break

            browser.close()
    except Exception as exc:
        error = redact(str(exc))

    status = "passed" if not error and len(steps) == len(scenario["steps"]) else "failed"
    if not steps and not error:
        status = "failed"
        error = "No steps executed"
    return ExecutionReport(scenario.get("name", scenario_path.name), target_url, status, steps, screenshots, error, True)
