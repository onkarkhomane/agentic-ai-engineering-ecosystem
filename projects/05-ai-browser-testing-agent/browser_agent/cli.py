from __future__ import annotations

import argparse
import os
import sys
import threading
from pathlib import Path

from demo_app.server import HTTPServer, Handler
from .runner import load_scenario, report_json, report_markdown, run_scenario


def build_parser() -> argparse.ArgumentParser:
    """Define the run and validate commands for JSON scenarios."""
    parser = argparse.ArgumentParser(prog="browser_agent")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run")
    run.add_argument("--scenario", required=True, type=Path)
    run.add_argument("--out", required=True, type=Path)
    run.add_argument("--demo", action="store_true")
    run.add_argument("--headless", action="store_true", default=True)
    run.add_argument("--timeout", type=int, default=5000)

    validate = sub.add_parser("validate")
    validate.add_argument("--scenario", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Validate or execute a scenario, write both reports, and return status."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            scenario = load_scenario(args.scenario.resolve())
            print(f"Scenario valid: {len(scenario['steps'])} steps")
            return 0

        server = None
        thread = None
        if args.demo:
            server = HTTPServer(("127.0.0.1", 8765), Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

        report = run_scenario(args.scenario.resolve(), args.out.resolve(),
                              os.environ.get("TEST_PASSWORD"), args.headless, args.timeout)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "execution.md").write_text(report_markdown(report), encoding="utf-8")
        (args.out / "execution.json").write_text(report_json(report), encoding="utf-8")
        print(f"Browser test {report.status}. Report: {args.out}")
        if server:
            server.shutdown()
            server.server_close()
        return 0 if report.status == "passed" else 1
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Runtime error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
