from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .generator import generate, suite_csv, suite_json, validate


def build_parser() -> argparse.ArgumentParser:
    """Define commands to generate a suite or check its JSON structure."""
    parser = argparse.ArgumentParser(prog="testcase_generator")
    sub = parser.add_subparsers(dest="command", required=True)

    generate_parser = sub.add_parser("generate")
    generate_parser.add_argument("--input", required=True, type=Path)
    generate_parser.add_argument("--out", required=True, type=Path)
    generate_parser.add_argument("--formats", default="json,csv", help="Comma-separated json,csv")

    validate_parser = sub.add_parser("validate")
    validate_parser.add_argument("--suite", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run a generator command and return input or runtime error statuses."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            if not args.suite.is_file():
                raise ValueError(f"Suite file not found: {args.suite}")
            data = args.suite.read_text(encoding="utf-8")
            parsed = __import__("json").loads(data)
            # This command checks the outer JSON shape; it does not execute cases.
            if not isinstance(parsed, dict) or not isinstance(parsed.get("cases"), list):
                raise ValueError("Suite JSON has an invalid structure")
            print("Suite is structurally valid")
            return 0

        if not args.input.is_file():
            raise ValueError(f"Input file not found: {args.input}")
        text = args.input.read_text(encoding="utf-8")
        formats = {item.strip() for item in args.formats.split(",")}
        if not formats or not formats <= {"json", "csv"}:
            raise ValueError("Unsupported --formats value; use json,csv")
        suite = generate(text)
        errors = validate(suite)
        if errors:
            raise ValueError("; ".join(errors))
        args.out.mkdir(parents=True, exist_ok=True)
        if "json" in formats:
            (args.out / "test_cases.json").write_text(suite_json(suite), encoding="utf-8")
        if "csv" in formats:
            (args.out / "test_cases.csv").write_text(suite_csv(suite), encoding="utf-8-sig")
        print(f"Generated {len(suite.cases)} test cases. Report: {args.out}")
        return 0
    except (ValueError, OSError, UnicodeDecodeError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
