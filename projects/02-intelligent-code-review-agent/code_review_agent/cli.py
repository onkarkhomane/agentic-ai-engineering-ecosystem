from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .reviewer import report_json, report_markdown, review_diff, review_source

SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def build_parser() -> argparse.ArgumentParser:
    """Define the review command and its source, output, and gate options."""
    parser = argparse.ArgumentParser(prog="code_review_agent")
    sub = parser.add_subparsers(dest="command", required=True)

    review = sub.add_parser("review")
    source = review.add_mutually_exclusive_group(required=True)
    source.add_argument("--source", type=Path)
    source.add_argument("--diff", type=Path)
    review.add_argument("--out", required=True, type=Path)
    review.add_argument("--format", choices=("markdown", "json", "both"), default="both")
    review.add_argument("--fail-on", choices=("none", "low", "medium", "high", "critical"), default="none")
    return parser


def should_fail(report, fail_on: str) -> bool:
    """Return whether any finding meets the requested severity threshold."""
    if fail_on == "none":
        return False
    threshold = SEVERITY_RANK[fail_on]
    return any(SEVERITY_RANK.get(item.severity, -1) >= threshold for item in report.findings)


def ensure_output_outside_source(source: Path | None, out: Path) -> None:
    """Prevent generated reports from being written into reviewed source."""
    if source is None:
        return
    source = source.resolve()
    out = out.resolve()
    if out == source or source in out.parents:
        raise ValueError("Output directory must be outside the source directory")


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return 0, 2, 4, or 1 for success, input, gate, or runtime errors."""
    args = build_parser().parse_args(argv)
    try:
        ensure_output_outside_source(args.source, args.out)
        if args.diff:
            diff_path = args.diff.resolve()
            if not diff_path.is_file():
                raise ValueError(f"Diff file not found: {diff_path}")
            diff_text = diff_path.read_text(encoding="utf-8")
            report = review_diff(diff_text)
        else:
            report = review_source(args.source.resolve())

        args.out.mkdir(parents=True, exist_ok=True)
        if args.format in ("markdown", "both"):
            (args.out / "review.md").write_text(report_markdown(report), encoding="utf-8")
        if args.format in ("json", "both"):
            (args.out / "review.json").write_text(report_json(report), encoding="utf-8")
        print(f"Review complete. Target unchanged. Findings: {len(report.findings)}. Report: {args.out}")
        return 4 if should_fail(report, args.fail_on) else 0
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
