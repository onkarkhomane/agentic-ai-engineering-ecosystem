from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import analyze, report_json, report_markdown, validate


def build_parser() -> argparse.ArgumentParser:
    """Define commands to validate data or create sprint/daily summaries."""
    parser = argparse.ArgumentParser(prog="team_productivity_agent")
    sub = parser.add_subparsers(dest="command", required=True)

    validate_parser = sub.add_parser("validate")
    validate_parser.add_argument("--data", required=True, type=Path)

    sprint_parser = sub.add_parser("sprint")
    sprint_parser.add_argument("--data", required=True, type=Path)
    sprint_parser.add_argument("--out", required=True, type=Path)
    sprint_parser.add_argument("--format", default="json,md")

    daily_parser = sub.add_parser("daily")
    daily_parser.add_argument("--date", required=True)
    daily_parser.add_argument("--data", required=True, type=Path)
    daily_parser.add_argument("--out", required=True, type=Path)
    daily_parser.add_argument("--format", default="json,md")
    return parser


def write_report(report, out: Path, format_value: str) -> None:
    """Write requested Markdown and/or JSON files under the output directory."""
    formats = {item.strip() for item in format_value.split(",")}
    if not formats or not formats <= {"json", "md"}:
        raise ValueError("Unsupported format; use json,md")
    out.mkdir(parents=True, exist_ok=True)
    prefix = "daily-summary" if report.period.startswith("DAILY") else "sprint-summary"
    if "json" in formats:
        (out / f"{prefix}.json").write_text(report_json(report), encoding="utf-8")
    if "md" in formats:
        (out / f"{prefix}.md").write_text(report_markdown(report), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Run a local snapshot command and return input or runtime error statuses."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            if not args.data.is_dir():
                raise ValueError(f"Data directory not found: {args.data}")
            count, warnings = validate(args.data.resolve())
            print(f"Validated {count} records; data-quality warnings: {len(warnings)}")
            for warning in warnings:
                print(f"warning: {warning}")
            return 0

        if not args.data.is_dir():
            raise ValueError(f"Data directory not found: {args.data}")
        if args.command == "daily":
            report = analyze(args.data.resolve(), period=f"DAILY-{args.date}", daily_date=args.date)
        else:
            report = analyze(args.data.resolve())
        write_report(report, args.out.resolve(), args.format)
        print(f"Report complete: {args.out}")
        return 0
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
