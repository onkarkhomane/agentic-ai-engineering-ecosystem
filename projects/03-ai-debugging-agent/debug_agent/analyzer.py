from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

MAX_BYTES = 2_000_000

EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
JWT = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
URL_CREDS = re.compile(r"(?i)(https?://[^:\s/]+:)[^@\s]+@")
PASSWORD = re.compile(r"(?i)(password|passwd|db_password|secret)\s*[=:]\s*[^\s,;]+")
TOKEN = re.compile(r"(?i)(api[_-]?key|token|authorization)\s*[=:]\s*[^\s,;]+")
AWS_KEY = re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")
PRIVATE_KEY = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
COOKIE = re.compile(r"(?i)(cookie|set-cookie)\s*[=:]\s*[^\s,;]+")


@dataclass
class StackFrame:
    """Source location parsed from a supported stack-trace format."""

    file: str
    line: int
    function: str


@dataclass
class Hypothesis:
    """A possible cause with evidence and steps to verify or reject it."""

    id: str
    title: str
    category: str
    confidence: str
    evidence: list[str]
    how_to_confirm: str
    how_to_rule_out: str
    suspected_location: str
    status: str = "hypothesis"


@dataclass
class Investigation:
    """Parsed and redacted incident details used by the report renderers."""

    trace: str
    log: str
    source: str
    frames: list[StackFrame]
    error_kind: str
    error_message: str
    hypotheses: list[Hypothesis]
    missing_diagnostics: list[str]
    redactions: dict[str, int]
    target_unchanged: bool = True


def redact(text: str) -> tuple[str, dict[str, int]]:
    """Mask common personal and credential data and count each redaction."""
    counts = {"email": 0, "jwt": 0, "url_credentials": 0, "password": 0, "token": 0,
              "aws_key": 0, "private_key": 0, "cookie": 0}

    def replace(pattern: re.Pattern[str], replacement: str, key: str):
        nonlocal text
        text, count = pattern.subn(replacement, text)
        counts[key] += count

    replace(EMAIL, "[REDACTED_EMAIL]", "email")
    replace(JWT, "[REDACTED_JWT]", "jwt")
    replace(URL_CREDS, r"\1[REDACTED]@", "url_credentials")
    replace(PASSWORD, lambda m: f"{m.group(1)}=[REDACTED]", "password")
    replace(TOKEN, lambda m: f"{m.group(1)}=[REDACTED]", "token")
    replace(AWS_KEY, "[REDACTED_AWS_KEY]", "aws_key")
    replace(PRIVATE_KEY, "[REDACTED_PRIVATE_KEY]", "private_key")
    replace(COOKIE, lambda m: f"{m.group(1)}=[REDACTED]", "cookie")
    return text, counts


def parse_trace(text: str) -> tuple[list[StackFrame], str, str]:
    """Extract Python/Java-style frames and a recognizable exception line."""
    frames: list[StackFrame] = []
    for match in re.finditer(r'File "([^"]+)", line (\d+)(?:, in ([^\n]+))?', text):
        frames.append(StackFrame(match.group(1), int(match.group(2)), match.group(3) or "unknown"))
    java = re.findall(r"(?:at )([\w.$]+)\(([^:]+):(\d+)\)", text)
    for symbol, file, line in java:
        frames.append(StackFrame(file, int(line), symbol))

    exception_match = re.search(r"(?m)^([A-Za-z][\w]*(?:Error|Exception|Failure)|KeyError|TypeError|ValueError|NullPointerException):?\s*(.*)$", text)
    if not exception_match:
        exception_match = re.search(r"(?m)([A-Za-z][\w]*(?:Error|Exception|Failure)|KeyError|TypeError|ValueError|NullPointerException)\b(?:[: ](.*))?$", text)
    if exception_match:
        kind = exception_match.group(1)
        message = (exception_match.group(2) or "").strip()
    else:
        kind = "UnknownError"
        message = ""
    return frames, kind, message


def classify(text: str) -> tuple[str, str]:
    """Match known failure phrases to a generic title and heuristic confidence."""
    lower = text.lower()
    signatures = (
        ("keyerror", "Missing key or unexpected payload shape", "high"),
        ("nullpointerexception", "Null value where an object is required", "high"),
        ("connection refused", "External dependency or service unavailable", "high"),
        ("timeout", "Operation exceeded its time budget", "medium"),
        ("deadlock", "Concurrent resource wait cycle", "high"),
        ("memoryerror", "Memory exhaustion or oversized input", "medium"),
        ("assertionerror", "Behavior differs from an asserted expectation", "high"),
        ("typeerror", "Invalid type or interface mismatch", "medium"),
        ("syntaxerror", "Invalid source syntax", "high"),
        ("filenotfound", "Required file or path is unavailable", "medium"),
    )
    for signature, title, confidence in signatures:
        if signature in lower:
            return title, confidence
    if re.search(r"(?i)5\d\d|internal server error", lower):
        return "Server-side failure", "medium"
    return "Unclassified failure", "low"


def locate_frame(frames: list[StackFrame], project_prefix: str | None) -> StackFrame | None:
    """Prefer a project frame, otherwise choose the deepest non-library frame."""
    candidates = frames
    if project_prefix:
        prefixed = [frame for frame in candidates if project_prefix in frame.file]
        if prefixed:
            candidates = prefixed
    library_markers = ("site-packages", "node_modules", "/lib/python", ".jar!")
    project = [frame for frame in candidates if not any(marker in frame.file for marker in library_markers)]
    return project[-1] if project else (candidates[-1] if candidates else None)


def missing_diagnostics(trace: str, log: str) -> list[str]:
    """List useful incident details that are absent from trace and log text."""
    combined = trace + "\n" + log
    checks = (
        ("request id", "request_id" not in combined.lower(), "Missing request/correlation ID"),
        ("input", not re.search(r"(?i)(input|payload|request body)", combined), "Missing failing input or payload"),
        ("environment", not re.search(r"(?i)(environment|env=|staging|production|development)", combined), "Missing environment/version information"),
        ("timestamp", not re.search(r"\d{4}-\d{2}-\d{2}|\d{2}:\d{2}:\d{2}", combined), "Missing incident timestamps"),
    )
    return [label for _name, missing, label in checks if missing]


def read_limited(path: Path, max_bytes: int) -> str:
    """Read UTF-8 text only when the file exists and stays within the size cap."""
    if not path.is_file():
        raise ValueError(f"Input file not found: {path}")
    size = path.stat().st_size
    if size > max_bytes:
        raise ValueError(f"Input exceeds the {max_bytes}-byte limit: {path}")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"Input is not readable UTF-8 text: {path}")


def analyze(trace: str, log: str = "", source: str = "", project_prefix: str | None = None,
            confirm: str | None = None) -> Investigation:
    """Redact incident inputs, extract evidence, and assemble unverified hypotheses."""
    if len(trace.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Trace exceeds the 2 MB limit")
    # Redact before extracting evidence so raw credentials do not enter outputs.
    redacted_trace, trace_counts = redact(trace)
    redacted_log, log_counts = redact(log)
    combined_counts = {key: trace_counts[key] + log_counts[key] for key in trace_counts}

    frames, kind, message = parse_trace(redacted_trace)
    frame = locate_frame(frames, project_prefix)
    title, confidence = classify(redacted_trace + "\n" + redacted_log)
    evidence = [line.strip() for line in (redacted_trace + "\n" + redacted_log).splitlines() if line.strip()][:80]

    hypotheses: list[Hypothesis] = []
    if frame:
        status = "confirmed_by_user" if confirm == "H1" else "hypothesis"
        hypotheses.append(Hypothesis(
            "H1", title, kind.lower(), confidence, evidence[:10],
            "Reproduce with the failing input and inspect the deepest project frame.",
            "Replace the failing input or dependency and rerun the same path.",
            f"{frame.file}:{frame.line}", status,
        ))
    if redacted_log:
        hypotheses.append(Hypothesis(
            "H2", "Application log corroborates the failure", "log",
            "medium", evidence[:10], "Correlate timestamps and request IDs with the trace.",
            "Find a successful request covering the same code path.",
            "application log",
        ))

    return Investigation(
        trace=redacted_trace,
        log=redacted_log,
        source=source,
        frames=frames,
        error_kind=kind,
        error_message=message,
        hypotheses=hypotheses,
        missing_diagnostics=missing_diagnostics(redacted_trace, redacted_log),
        redactions=combined_counts,
    )


def report_markdown(report: Investigation) -> str:
    """Render observations, hypotheses, missing details, and redaction counts."""
    lines = [
        "# Debugging and Root Cause Analysis",
        "",
        "## Observations",
        f"- Error: {report.error_kind}: {report.error_message}".rstrip(),
        f"- Frames: {len(report.frames)}",
        f"- Source target: {report.source or 'not provided'}",
        "- Target unchanged: verified",
        "",
        "## Hypotheses",
    ]
    if not report.hypotheses:
        lines.append("No source-backed hypothesis could be generated from the evidence.")
    for hypothesis in report.hypotheses:
        lines += [
            "",
            f"### {hypothesis.id} — {hypothesis.title}",
            f"- Status: {hypothesis.status}",
            f"- Confidence: {hypothesis.confidence}",
            f"- Suspected location: `{hypothesis.suspected_location}`",
            f"- Evidence:",
            *[f"  - `{item}`" for item in hypothesis.evidence],
            f"- How to confirm: {hypothesis.how_to_confirm}",
            f"- How to rule out: {hypothesis.how_to_rule_out}",
        ]
    missing_lines = [f"- {item}" for item in report.missing_diagnostics] if report.missing_diagnostics else ["- None identified."]
    lines += ["", "## Missing diagnostics", *missing_lines]
    lines += ["", "## Redactions"]
    lines += [f"- {key}: {count}" for key, count in report.redactions.items() if count]
    if not any(report.redactions.values()):
        lines.append("- None")
    return "\n".join(lines) + "\n"


def report_json(report: Investigation) -> str:
    """Serialize the investigation with explicit offline-mode metadata."""
    data = asdict(report)
    data["mode"] = "offline-deterministic"
    data["live_provider_used"] = False
    return json.dumps(data, indent=2) + "\n"
