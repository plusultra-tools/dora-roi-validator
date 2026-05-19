"""dora-roi command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dora_roi_validator import __version__
from dora_roi_validator.checks import run_all_checks
from dora_roi_validator.parser import parse_register


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dora-roi",
        description=(
            "DORA Register of Information data-quality preflight. Runs the "
            "EBA data-quality checks on your xBRL-CSV before submission and "
            "emits a row-by-row error report with verbatim rule citations."
        ),
    )
    parser.add_argument("--version", action="version", version=f"dora-roi-validator {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Validate a Register of Information file.")
    check.add_argument("register_path", help="Path to the RoI xBRL-CSV file.")
    check.add_argument("--output", help="Write JSON error report to this path.")
    check.add_argument("--report-md", help="Write Markdown error report to this path.")
    check.add_argument(
        "--rule-set",
        default="2026",
        choices=["2026"],
        help="EBA rule-set version. Default: 2026.",
    )

    return parser


def _render_markdown(result_dict: dict[str, object]) -> str:
    rows = result_dict.get("rows_checked", 0)
    passed = result_dict.get("passed", False)
    errors = result_dict.get("errors", [])
    lines = ["# DORA RoI validation report", ""]
    status = "PASS" if passed else "FAIL"
    lines.append(f"**Status:** {status}")
    lines.append(f"**Rows checked:** {rows}")
    lines.append(f"**Errors:** {result_dict.get('error_count', 0)}")
    lines.append(f"**Warnings:** {result_dict.get('warning_count', 0)}")
    lines.append("")
    if isinstance(errors, list) and errors:
        lines.append("## Findings")
        for e in errors:
            if not isinstance(e, dict):
                continue
            lines.append("")
            lines.append(f"### Row {e.get('row_index')} -- rule {e.get('rule_id')} ({e.get('severity')})")
            lines.append("")
            lines.append(f"- **Field:** `{e.get('field')}`")
            lines.append(f"- **Observed:** `{e.get('observed')}`")
            lines.append(f"- **Expected:** {e.get('expected')}")
            lines.append("")
            lines.append("> " + str(e.get("rule_text", "")))
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check":
        try:
            rows = parse_register(args.register_path)
        except (FileNotFoundError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2

        result = run_all_checks(rows, rule_set=args.rule_set)
        result_dict = result.as_dict()

        if args.output:
            Path(args.output).write_text(json.dumps(result_dict, indent=2), encoding="utf-8")
        if args.report_md:
            Path(args.report_md).write_text(_render_markdown(result_dict), encoding="utf-8")

        if not args.output and not args.report_md:
            print(json.dumps(result_dict, indent=2))

        return 0 if result.passed else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
