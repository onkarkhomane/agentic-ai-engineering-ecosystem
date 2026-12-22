from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class TestCase:
    """One draft test linked to a requirement section."""

    id: str
    requirement_id: str
    type: str
    priority: str
    technique: str
    title: str
    steps: list[str]
    test_data: list[dict[str, str]]
    expected: str
    status: str = "pending"


@dataclass
class Suite:
    """Generated cases, unresolved questions, and requirement-to-case links."""

    cases: list[TestCase]
    open_questions: list[str]
    traceability: dict[str, list[str]]


def parse_requirement_sections(text: str) -> list[tuple[str, str]]:
    """Split Markdown requirements at headings and use each heading ID."""
    sections: list[tuple[str, str]] = []
    current_id = "REQ"
    for line in text.splitlines():
        heading = re.match(r"^#{1,6}\s+([A-Za-z0-9_-]+).*", line.strip())
        if heading:
            current_id = heading.group(1)
            sections.append((current_id, ""))
        elif sections:
            sections[-1] = (sections[-1][0], sections[-1][1] + line + "\n")
    if not sections:
        sections.append(("REQ", text))
    return sections


def escape_csv_formula(value: str) -> str:
    """Prefix spreadsheet formula markers so exported text stays plain data."""
    if value.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def generate(text: str) -> Suite:
    """Create deterministic draft cases from supported requirement phrases.

    The generator recognizes a small set of boundary and vague-word patterns;
    it does not interpret arbitrary natural language.
    """
    if not text.strip():
        raise ValueError("Requirement input is empty")
    if len(text.encode("utf-8")) > 200_000:
        raise ValueError("Requirement input exceeds 200 KB")

    cases: list[TestCase] = []
    questions: list[str] = []
    traceability: dict[str, list[str]] = {}
    sections = parse_requirement_sections(text)

    for req_id, body in sections:
        if req_id == "REQ" and body == "":
            body = text
        lower = body.lower()
        local: list[str] = []

        minimum = re.search(r"minimum[^\d]*(\d+)", lower)
        maximum = re.search(r"(?:up to|maximum|max)[^\d]*(\d+)", lower)

        # Boundary-value cases test just below, at, and just above a minimum.
        if minimum:
            value = int(minimum.group(1))
            for title, test_value, case_type, expected in (
                (f"Order total of {value - 1} is rejected", value - 1, "negative", "Order is rejected at minimum minus one"),
                (f"Order total of {value} is accepted", value, "positive", "Order is accepted at the minimum"),
                (f"Order total of {value + 1} is accepted", value + 1, "boundary", "Order is accepted at minimum plus one"),
            ):
                case_id = f"TC-{req_id}-{len(cases) + 1:03d}"
                cases.append(TestCase(case_id, req_id, case_type, "high", "boundary value analysis",
                                      title, ["Open checkout", "Set cart/order total", "Submit checkout"],
                                      [{"field": "order_total", "value": str(test_value)}], expected))
                local.append(case_id)

        if maximum:
            value = int(maximum.group(1))
            for title, test_value, case_type, expected in (
                (f"Quantity of {value} is accepted", value, "positive", "Quantity is accepted"),
                (f"Quantity of {value + 1} is rejected", value + 1, "negative", "Quantity above maximum is rejected"),
            ):
                case_id = f"TC-{req_id}-{len(cases) + 1:03d}"
                cases.append(TestCase(case_id, req_id, case_type, "high", "boundary value analysis",
                                      title, ["Open product", "Set quantity", "Add to cart"],
                                      [{"field": "quantity", "value": str(test_value)}], expected))
                local.append(case_id)

        if "positive integer" in lower:
            for title, test_value, case_type, expected in (
                ("Quantity of zero is rejected", 0, "negative", "Zero quantity is rejected"),
                ("Negative quantity is rejected", -1, "negative", "Negative quantity is rejected"),
            ):
                case_id = f"TC-{req_id}-{len(cases) + 1:03d}"
                cases.append(TestCase(case_id, req_id, case_type, "high", "equivalence partitioning",
                                      title, ["Open product", "Set quantity", "Add to cart"],
                                      [{"field": "quantity", "value": str(test_value)}], expected))
                local.append(case_id)

        for vague in ("quickly", "appropriate", "secure", "user-friendly", "TBD"):
            if vague in lower:
                questions.append(f"Q-{len(questions)+1:03d}: Clarify the measurable meaning of '{vague}'.")

        if not local:
            case_id = f"TC-{req_id}-001"
            cases.append(TestCase(case_id, req_id, "positive", "medium", "happy path",
                                  f"Verify the requirement described under {req_id}",
                                  ["Prepare valid input", "Perform the described action", "Observe the result"],
                                  [{"field": "valid_input", "value": "representative valid value"}],
                                  "The requirement is satisfied without an error"))
            local.append(case_id)
        traceability[req_id] = local

    return Suite(cases, questions, traceability)


def validate(suite: Suite) -> list[str]:
    """Return structural problems found in a generated suite."""
    errors: list[str] = []
    ids = [case.id for case in suite.cases]
    if len(ids) != len(set(ids)):
        errors.append("Duplicate test-case IDs")
    for case in suite.cases:
        if not case.requirement_id or not case.expected or not case.steps:
            errors.append(f"Incomplete test case: {case.id}")
    return errors


def suite_json(suite: Suite) -> str:
    """Serialize a suite for scripts and other tools."""
    return json.dumps(asdict(suite), indent=2) + "\n"


def suite_csv(suite: Suite) -> str:
    """Create spreadsheet-friendly rows, joining lists into readable cells."""
    import io
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["id", "requirement_id", "type", "priority", "technique", "title", "steps", "test_data", "expected", "status"])
    for case in suite.cases:
        writer.writerow([
            escape_csv_formula(case.id), escape_csv_formula(case.requirement_id),
            case.type, case.priority,
            case.technique, escape_csv_formula(case.title), " | ".join(case.steps),
            json.dumps(case.test_data), escape_csv_formula(case.expected), case.status,
        ])
    return stream.getvalue()
