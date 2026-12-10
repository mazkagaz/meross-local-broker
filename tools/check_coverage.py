#!/usr/bin/env python3
"""Validate a coverage report and enforce the coverage gates.

Usage:
    python3 tools/check_coverage.py --coverage coverage.json [--markdown out.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs" / "schemas" / "coverage-v1.schema.json"


class CoverageError(ValueError):
    """A coverage report violates a gate."""


def load_report(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise CoverageError(f"{path}: report must be an object")
    return value


def validate_schema(report: Dict[str, Any]) -> List[str]:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)
    return [f"{'/'.join(map(str, error.path)) or '<root>'}: {error.message}"
            for error in validator.iter_errors(report)]


def check_gates(report: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    for entry in report.get("statuses") or []:
        namespace = entry.get("namespace")
        status = entry.get("status")
        if not namespace:
            errors.append("status entry has no namespace")
        if status == "unknown" and entry.get("profiles"):
            errors.append(f"{namespace}: unknown used by a production profile")
        if status == "unsupported":
            if not entry.get("reason"):
                errors.append(f"{namespace}: unsupported without reason")
            if not entry.get("evidence"):
                errors.append(f"{namespace}: unsupported without evidence")
    for device in report.get("devices") or []:
        if device.get("status") == "unknown" and not device.get("unknown"):
            errors.append(
                f"{device.get('type')}: unknown device without unknown list")
    return errors


def render_markdown(report: Dict[str, Any]) -> str:
    lines = ["# Coverage matrix", "", "| Namespace | Status | Owner |",
             "| --- | --- | --- |"]
    for entry in report.get("statuses") or []:
        owner = entry.get("owner") or {}
        label = owner.get("name", "")
        lines.append(
            f"| `{entry.get('namespace', '')}` | {entry.get('status', '')} | "
            f"{label} |")
    summary = report.get("summary") or {}
    lines.extend(["", "## Summary", ""])
    for key in sorted(summary):
        lines.append(f"- `{key}`: {summary[key]}")
    return "\n".join(lines) + "\n"


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", required=True)
    parser.add_argument("--markdown")
    args = parser.parse_args(list(argv) if argv is not None else None)
    report = load_report(Path(args.coverage))
    errors = validate_schema(report)
    if not errors:
        errors = check_gates(report)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    if args.markdown:
        Path(args.markdown).write_text(render_markdown(report), encoding="utf-8")
    print("coverage report is valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
