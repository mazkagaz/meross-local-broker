#!/usr/bin/env python3
"""Check that README and DOCS describe exactly the add-on options."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import yaml

ROOT = Path(__file__).resolve().parents[1]
OPTION_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|")
DOC_RE = re.compile(r"^\s*-\s+\*\*`([^`]+)`\*\*\s+\(([^)]+)\)")


def _section(text: str, heading: str) -> str:
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.strip() == heading:
            start = index + 1
            break
    if start is None:
        raise ValueError(f"section {heading!r} not found")
    end = len(lines)
    for index in range(start, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    return "\n".join(lines[start:end])


def _normalize(value: object) -> str:
    text = str(value).strip().strip("`").strip().lower()
    if text in ("", "empty", "vide", "(empty)", "(vide)"):
        return ""
    return text


def _config_options(path: Path) -> Dict[str, str]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    options = data.get("options")
    schema = data.get("schema")
    if not isinstance(options, dict) or not isinstance(schema, dict):
        raise ValueError("config.yaml must contain options and schema objects")
    if set(options) != set(schema):
        raise ValueError("options and schema contain different keys")
    return {name: _normalize(value) for name, value in options.items()}


def _readme_options(path: Path) -> Dict[str, str]:
    text = path.read_text(encoding="utf-8")
    section = _section(text, "## Options")
    result = {}
    for line in section.splitlines():
        match = OPTION_RE.match(line)
        if match:
            result[match.group(1).strip()] = _normalize(match.group(2))
    if not result:
        raise ValueError(f"no option table found in {path}")
    return result


def _docs_options(path: Path) -> Dict[str, str]:
    text = path.read_text(encoding="utf-8")
    section = _section(text, "## Options")
    result = {}
    for line in section.splitlines():
        match = DOC_RE.match(line)
        if match:
            raw = match.group(2).split(",", 1)[0].strip()
            value = re.search(r"`([^`]+)`", raw)
            result[match.group(1).strip()] = _normalize(
                value.group(1) if value else raw)
    if not result:
        raise ValueError(f"no option list found in {path}")
    return result


def check_document(path: Path, actual: Dict[str, str],
                   expected: Dict[str, str]) -> List[str]:
    errors = []
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    if missing:
        errors.append(f"{path}: missing options {', '.join(missing)}")
    if extra:
        errors.append(f"{path}: unknown options {', '.join(extra)}")
    for name in sorted(set(actual) & set(expected)):
        if actual[name] != expected[name]:
            errors.append(
                f"{path}: {name}: default {actual[name]!r} != {expected[name]!r}")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)
    root = Path(args.root)
    try:
        expected = _config_options(root / "meross_local_broker" / "config.yaml")
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"options documentation check failed: {error}", file=sys.stderr)
        return 2
    errors = []
    for relative in ("README.md", "README.fr.md",
                     "meross_local_broker/DOCS.md",
                     "meross_local_broker/DOCS.fr.md"):
        path = root / relative
        try:
            actual = (_readme_options(path) if relative.startswith("README")
                      else _docs_options(path))
        except (OSError, ValueError) as error:
            errors.append(str(error))
            continue
        errors.extend(check_document(path, actual, expected))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("add-on options documentation is in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
