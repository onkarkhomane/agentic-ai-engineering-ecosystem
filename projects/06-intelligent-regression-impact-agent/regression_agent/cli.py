from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import analyze, report_json, report_markdown, dependency_graph


def build_parser() -> argparse.ArgumentParser:
    """Define commands for catalog-based analysis and import-graph display."""
    parser = argparse.ArgumentParser(prog="regression_agent")
    sub = parser.add_subparsers(dest="command", required=True)

    analyze_parser = sub.add_parser("analyze")
    analyze_parser.add_argument("--diff", required=True, type=Path)
    analyze_parser.add_argument("--catalog", required=True, type=Path)
    analyze_parser.add_argument("--source-root", type=Path)
    analyze_parser.add_argument("--budget-minutes", type=float)
    analyze_parser.add_argument("--out", required=True, type=Path)

    graph_parser = sub.add_parser("graph")
    graph_parser.add_argument("--source-root", required=True, type=Path)
    graph_parser.add_argument("--module")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run a regression analysis or graph command and return an exit status."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "graph":
            if not args.source_root.is_dir():
                raise ValueError(f"Source root not found: {args.source_root}")
            graph = dependency_graph(args.source_root.resolve())
            for module, imports in sorted(graph.items()):
                if args.module and args.module not in imports:
                    continue
                print(f"{module}: {', '.join(sorted(imports))}")
            return 0

        if not args.diff.is_file():
            raise ValueError(f"Diff file not found: {args.diff}")
        if args.budget_minutes is not None and args.budget_minutes <= 0:
            raise ValueError("Budget must be positive")
        report = analyze(args.diff.resolve(), args.catalog.resolve(),
                         args.source_root.resolve() if args.source_root else None,
                         args.budget_minutes)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "impact_report.md").write_text(report_markdown(report), encoding="utf-8")
        (args.out / "impact_report.json").write_text(report_json(report), encoding="utf-8")
        print(f"Impact analysis complete. Report: {args.out}")
        return 0
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
