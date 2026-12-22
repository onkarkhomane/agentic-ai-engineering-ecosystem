from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import analyze, read_limited, report_json, report_markdown


def build_parser() -> argparse.ArgumentParser:
    """Define trace/text inputs, optional context, and report options."""
    parser = argparse.ArgumentParser(prog="debug_agent")
    sub = parser.add_subparsers(dest="command", required=True)

    analyze_parser = sub.add_parser("analyze")
    input_group = analyze_parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--trace", type=Path)
    input_group.add_argument("--text", type=str)
    analyze_parser.add_argument("--log", type=Path)
    analyze_parser.add_argument("--source", type=Path)
    analyze_parser.add_argument("--project-prefix")
    analyze_parser.add_argument("--confirm-hypothesis")
    analyze_parser.add_argument("--out", required=True, type=Path)
    analyze_parser.add_argument("--format", choices=("markdown", "json", "both"), default="both")
    analyze_parser.add_argument("--max-bytes", type=int, default=2_000_000)
    return parser


def ensure_output_outside_source(source: Path | None, out: Path) -> None:
    """Prevent report files from being placed inside the supplied source tree."""
    if source is None:
        return
    source = source.resolve()
    out = out.resolve()
    if out == source or source in out.parents:
        raise ValueError("Output directory must be outside the source directory")


def main(argv: list[str] | None = None) -> int:
    """Run the investigation CLI and return a documented process status."""
    args = build_parser().parse_args(argv)
    try:
        if args.text is not None:
            trace = args.text
        else:
            trace = read_limited(args.trace.resolve(), args.max_bytes)
        log = read_limited(args.log.resolve(), args.max_bytes) if args.log else ""
        ensure_output_outside_source(args.source, args.out)
        report = analyze(trace, log, str(args.source) if args.source else "", args.project_prefix,
                         args.confirm_hypothesis)
        args.out.mkdir(parents=True, exist_ok=True)
        if args.format in ("markdown", "both"):
            (args.out / "investigation.md").write_text(report_markdown(report), encoding="utf-8")
        if args.format in ("json", "both"):
            (args.out / "investigation.json").write_text(report_json(report), encoding="utf-8")
        print(f"Analysis complete. Target unchanged. Report: {args.out}")
        return 0
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
