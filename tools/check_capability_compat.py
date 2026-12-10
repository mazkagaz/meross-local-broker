#!/usr/bin/env python3
"""Check capability contract compatibility and parent ranges.

Usage:
    python3 tools/check_capability_compat.py --base old.yaml --head new.yaml
    python3 tools/check_capability_compat.py --parent module.yaml --head cap.yaml
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List

import yaml
from packaging.version import InvalidVersion, Version

_RANGE_RE = re.compile(r"^\s*\^?\s*([0-9]+)(?:\.([0-9]+))?")


def load(path: Path) -> Dict[str, Any]:
    if path.suffix in (".yaml", ".yml"):
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    else:
        value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: manifest must be an object")
    return value


def _field_signature(field: Any) -> str:
    if not isinstance(field, dict):
        return json.dumps(field, sort_keys=True)
    return json.dumps(field, sort_keys=True, separators=(",", ":"))


def contract(capability: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    provides = capability.get("provides") or {}
    fields = {
        name: _field_signature(value)
        for name, value in (provides.get("fields") or {}).items()
    }
    commands = {
        name: _field_signature(value)
        for name, value in (provides.get("commands") or {}).items()
    }
    return {"fields": fields, "commands": commands}


def _major(version: str) -> int | None:
    try:
        return Version(str(version)).major
    except InvalidVersion:
        return None


def diff_contract(base: Dict[str, Any], head: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    before = contract(base)
    after = contract(head)
    base_major = _major(base.get("version", "0"))
    head_major = _major(head.get("version", "0"))
    if base_major is None or head_major is None:
        return ["invalid capability version"]
    breaking: List[str] = []
    for kind in ("fields", "commands"):
        for name, signature in before[kind].items():
            if name not in after[kind]:
                breaking.append(f"{kind}.{name} removed")
            elif after[kind][name] != signature:
                breaking.append(f"{kind}.{name} changed")
    if breaking and head_major <= base_major:
        for item in breaking:
            errors.append(f"breaking change without major bump: {item}")
    return errors


def _range_major(spec: str) -> int | None:
    match = _RANGE_RE.match(spec)
    if match is None:
        return None
    return int(match.group(1))


def check_parent(parent: Dict[str, Any], capability: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    cap_name = capability.get("name")
    cap_major = _major(capability.get("version", "0"))
    if cap_major is None:
        return ["invalid capability version"]
    for entry in parent.get("composes") or []:
        candidates = entry.get("candidates") or [entry]
        for candidate in candidates:
            if candidate.get("name") != cap_name:
                continue
            range_major = _range_major(str(candidate.get("range", "")))
            if range_major is None:
                errors.append(f"{cap_name}: invalid capability range")
            elif range_major != cap_major:
                errors.append(
                    f"{cap_name}: parent range {candidate.get('range')} "
                    f"does not match major {cap_major}")
    return errors


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base")
    parser.add_argument("--head", required=True)
    parser.add_argument("--parent", action="append", default=[])
    args = parser.parse_args(list(argv) if argv is not None else None)
    head = load(Path(args.head))
    errors: List[str] = []
    if args.base:
        errors.extend(diff_contract(load(Path(args.base)), head))
    for parent_path in args.parent:
        errors.extend(check_parent(load(Path(parent_path)), head))
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if errors:
        return 1
    print("capability contract is compatible.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
