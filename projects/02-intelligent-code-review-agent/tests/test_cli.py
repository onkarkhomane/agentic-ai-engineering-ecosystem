from code_review_agent.cli import main


def test_diff_cli_writes_reports_and_returns_gate_exit(tmp_path):
    """The CLI writes both report formats and uses exit code 4 when the gate fails."""
    diff = tmp_path / "change.diff"
    diff.write_text(
        "diff --git a/app.py b/app.py\n+++ b/app.py\n"
        "@@ -1,1 +1,3 @@\n+PASSWORD = \"secret-value\"\n+cursor.execute(f\"SELECT * FROM users WHERE id={id}\")\n",
        encoding="utf-8",
    )
    out = tmp_path / "output"

    exit_code = main(["review", "--diff", str(diff), "--out", str(out), "--fail-on", "high"])

    assert exit_code == 4
    assert (out / "review.md").is_file()
    assert (out / "review.json").is_file()


def test_source_cli_rejects_output_inside_source(tmp_path):
    """Reports cannot be written into the tree being reviewed."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "app.py").write_text("print('ok')\n", encoding="utf-8")

    exit_code = main(["review", "--source", str(source), "--out", str(source / "output")])

    assert exit_code == 2


def test_missing_diff_returns_input_error(tmp_path):
    """A missing diff file returns the documented input-error code."""
    exit_code = main(["review", "--diff", str(tmp_path / "missing.diff"), "--out", str(tmp_path / "output")])

    assert exit_code == 2
