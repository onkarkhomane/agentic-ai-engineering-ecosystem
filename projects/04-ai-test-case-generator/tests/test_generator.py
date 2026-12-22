import pytest

from testcase_generator.generator import (
    Suite,
    TestCase as GeneratedTestCase,
    generate,
    suite_csv,
    suite_json,
    validate,
)


def test_positive_negative_and_boundary_cases():
    """Recognized limits produce positive, negative, and boundary draft cases."""
    suite = generate("# CHK-01\nThe minimum order is 100.\nUp to 10 units may be ordered.\nQuantity shall be positive integer.")

    types = {case.type for case in suite.cases}
    titles = " ".join(case.title for case in suite.cases)
    assert {"positive", "negative", "boundary"} <= types
    assert "99" in titles
    assert "100" in titles
    assert "11" in titles
    assert validate(suite) == []


def test_duplicate_ids_are_prevented():
    """Each generated test case has a distinct identifier."""
    suite = generate("# REQ-1\nMinimum order is 100.")
    ids = [case.id for case in suite.cases]

    assert len(ids) == len(set(ids))


def test_empty_input_is_rejected():
    """Blank requirements cannot produce misleading placeholder tests."""
    with pytest.raises(ValueError, match="empty"):
        generate("  ")


def test_large_input_is_rejected():
    """Oversized input is rejected before pattern processing."""
    with pytest.raises(ValueError, match="200 KB"):
        generate("x" * 200_001)


def test_vague_requirement_adds_open_question():
    """Unmeasurable requirement language is returned for human clarification."""
    suite = generate("# LOGIN-03\nLogin must be quick and secure.")

    assert suite.open_questions


def test_exports_are_structured_and_csv_formula_safe():
    """JSON remains structured and CSV includes stable named columns."""
    suite = Suite(
        cases=[
            GeneratedTestCase(
                id="=1+1",
                requirement_id="-REQ-01",
                type="positive",
                priority="high",
                technique="example",
                title="@open spreadsheet formula",
                steps=["Check result"],
                test_data=[{"field": "amount", "value": "100"}],
                expected="+accepted",
            )
        ],
        open_questions=[],
        traceability={},
    )

    parsed = __import__("json").loads(suite_json(suite))
    csv_text = suite_csv(suite)
    assert parsed["cases"]
    assert "requirement_id" in csv_text
    assert "'=1+1" in csv_text
    assert "'-REQ-01" in csv_text
    assert "'@open spreadsheet formula" in csv_text
    assert "'+accepted" in csv_text
