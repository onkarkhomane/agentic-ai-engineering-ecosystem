from debug_agent.cli import main


def test_trace_cli_writes_reports(tmp_path):
    """The trace command writes human-readable and structured reports."""
    trace = tmp_path / "trace.log"
    trace.write_text("  File \"app/pricing.py\", line 41, in compute_total\nKeyError: 'sku'\n", encoding="utf-8")
    out = tmp_path / "output"

    exit_code = main(["analyze", "--trace", str(trace), "--project-prefix", "app/", "--out", str(out)])

    assert exit_code == 0
    assert (out / "investigation.md").is_file()
    assert (out / "investigation.json").is_file()


def test_missing_trace_returns_input_error(tmp_path):
    """A trace path that does not exist returns the input-error status."""
    exit_code = main(["analyze", "--trace", str(tmp_path / "missing.log"), "--out", str(tmp_path / "output")])

    assert exit_code == 2


def test_output_inside_source_is_rejected(tmp_path):
    """The CLI refuses to write generated reports into supplied source."""
    source = tmp_path / "source"
    source.mkdir()

    exit_code = main(["analyze", "--text", "KeyError: 'sku'", "--source", str(source), "--out", str(source / "output")])

    assert exit_code == 2
