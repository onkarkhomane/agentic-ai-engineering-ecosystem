from testcase_generator.cli import main


def test_generate_writes_json_and_csv(tmp_path):
    """The default generator command creates the documented CSV and JSON files."""
    input_file = tmp_path / "requirements.md"
    input_file.write_text("# CHK-01\nMinimum order is 100.\n", encoding="utf-8")
    out = tmp_path / "output"

    exit_code = main(["generate", "--input", str(input_file), "--out", str(out)])

    assert exit_code == 0
    assert (out / "test_cases.json").is_file()
    assert (out / "test_cases.csv").is_file()


def test_missing_input_returns_error(tmp_path):
    """A missing requirement file returns an input-error code."""
    exit_code = main(["generate", "--input", str(tmp_path / "missing.md"), "--out", str(tmp_path / "output")])

    assert exit_code == 2


def test_unknown_format_returns_error(tmp_path):
    """Unsupported output formats fail clearly instead of being ignored."""
    input_file = tmp_path / "requirements.md"
    input_file.write_text("# REQ-1\nThe system shall accept valid input.", encoding="utf-8")

    exit_code = main(["generate", "--input", str(input_file), "--out", str(tmp_path / "output"), "--formats", "xlsx"])

    assert exit_code == 2
