from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import analyze, report_json, report_markdown, scan_source


def ensure_output_outside_source(source: Path, out: Path) -> None:
    """Keep generated files out of the source tree being analyzed."""
    source = source.resolve()
    out = out.resolve()
    if out == source or source in out.parents:
        raise ValueError("Output directory must be outside the source directory")


def build_parser() -> argparse.ArgumentParser:
    """Define the read-only analyze and file-ranking scan commands."""
    parser = argparse.ArgumentParser(prog="dev_assistant")
    sub = parser.add_subparsers(dest="command", required=True)

    analyze_parser = sub.add_parser("analyze")
    analyze_parser.add_argument("--requirement", required=True, type=Path)
    analyze_parser.add_argument("--source", required=True, type=Path)
    analyze_parser.add_argument("--out", required=True, type=Path)
    analyze_parser.add_argument("--max-files", type=int, default=8)

    scan_parser = sub.add_parser("scan")
    scan_parser.add_argument("--source", required=True, type=Path)
    scan_parser.add_argument("--requirement", required=True, type=Path)
    scan_parser.add_argument("--max-files", type=int, default=8)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run a CLI command and return an exit code for success or failure."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "scan":
            source = args.source.resolve()
            requirement = args.requirement.read_text(encoding="utf-8")
            if not source.is_dir():
                raise ValueError(f"Source directory not found: {source}")
            for item in scan_source(source, requirement, args.max_files):
                print(f"{item.score}\t{item.path}\t{', '.join(item.reasons)}")
            return 0

        source = args.source.resolve()
        out = args.out.resolve()
        ensure_output_outside_source(source, out)
        report = analyze(args.requirement.resolve(), source, args.max_files)
        out.mkdir(parents=True, exist_ok=True)
        (out / "analysis.md").write_text(report_markdown(report), encoding="utf-8")
        (out / "analysis.json").write_text(report_json(report), encoding="utf-8")
        (out / "proposed_changes.patch").write_text(report.patch, encoding="utf-8")
        print(f"Analysis complete. Target unchanged. Report: {out / 'analysis.md'}")
        return 0
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
