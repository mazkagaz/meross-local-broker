#!/usr/bin/env python3
"""Validate the schema 4 JSON schemas and reference documents.

Usage: python3 tools/check_json_schemas.py [--root PATH]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable, List

import jsonschema
import yaml
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "docs" / "schemas"
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "schema4"
_REQUIREMENT_RE = re.compile(r"^\s*>=\s*([0-9][0-9A-Za-z.\-]*)\s*$")


class SchemaCheckError(ValueError):
    """A schema or reference document is invalid."""


def load_schema(path: Path) -> jsonschema.Draft202012Validator:
    schema = json.loads(path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def check_schema_files(schema_dir: Path = SCHEMA_DIR) -> List[str]:
    errors: List[str] = []
    paths = sorted(schema_dir.glob("*.schema.json"))
    if not paths:
        return [f"no schema files in {schema_dir}"]
    for path in paths:
        try:
            load_schema(path)
        except Exception as error:  # noqa: BLE001 - report every schema
            errors.append(f"{path.name}: {error}")
    runtime = (ROOT / "meross_local_broker" / "rootfs" / "opt" /
               "custom_broker" / "device_profiles" / "schema_v4.json")
    docs = schema_dir / "profile-v4.schema.json"
    if runtime.is_file() and docs.is_file():
        try:
            if json.loads(runtime.read_text(encoding="utf-8")) != json.loads(
                    docs.read_text(encoding="utf-8")):
                errors.append("device_profiles/schema_v4.json is stale")
        except Exception as error:  # noqa: BLE001 - report the copy
            errors.append(f"schema_v4.json: {error}")
    return errors


def _format(error: jsonschema.ValidationError) -> str:
    path = "/".join(str(part) for part in error.path) or "<root>"
    return f"{path}: {error.message}"


def _validate(
        document: dict,
        schema_name: str,
        schema_dir: Path,
) -> List[str]:
    schema_path = schema_dir / schema_name
    if not schema_path.is_file():
        return [f"missing schema {schema_path}"]
    try:
        validator = load_schema(schema_path)
    except Exception as error:  # noqa: BLE001 - report the schema itself
        return [f"{schema_name}: {error}"]
    return [_format(error) for error in validator.iter_errors(document)]


def _schema4_engine_ok(document: dict) -> bool:
    requirement = (document.get("profile") or {}).get("requires_engine")
    if not isinstance(requirement, str):
        return False
    match = _REQUIREMENT_RE.fullmatch(requirement)
    if match is None:
        return False
    try:
        return Version(match.group(1)) >= Version("3.0")
    except InvalidVersion:
        return False


def validate_profile(document: dict, schema_dir: Path = SCHEMA_DIR) -> List[str]:
    errors = _validate(document, "profile-v4.schema.json", schema_dir)
    if errors:
        return errors
    if not _schema4_engine_ok(document):
        errors.append("profile.requires_engine must be >=3.0")
    return errors


def validate_module(document: dict, schema_dir: Path = SCHEMA_DIR) -> List[str]:
    return _validate(document, "module-v1.schema.json", schema_dir)


def validate_capability(document: dict,
                        schema_dir: Path = SCHEMA_DIR) -> List[str]:
    return _validate(document, "capability-v1.schema.json", schema_dir)


def validate_engine_manifest(document: dict,
                             schema_dir: Path = SCHEMA_DIR) -> List[str]:
    return _validate(document, "engine-manifest-v1.schema.json", schema_dir)


def validate_reference_documents(
        fixture_dir: Path = FIXTURE_DIR,
        schema_dir: Path = SCHEMA_DIR,
) -> List[str]:
    errors: List[str] = []
    checks = (
        ("profile-valid.yaml", "profile-v4.schema.json", validate_profile),
        ("module-valid.yaml", "module-v1.schema.json", validate_module),
        ("capability-valid.yaml", "capability-v1.schema.json",
         validate_capability),
    )
    for filename, _schema, check in checks:
        path = fixture_dir / filename
        if not path.is_file():
            errors.append(f"missing fixture {path}")
            continue
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception as error:  # noqa: BLE001 - report the fixture
            errors.append(f"{filename}: {error}")
            continue
        for error in check(document, schema_dir):
            errors.append(f"{filename}: {error}")
    return errors


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--schema-dir", default=None)
    parser.add_argument("--fixture-dir", default=None)
    args = parser.parse_args(list(argv) if argv is not None else None)
    root = Path(args.root).resolve()
    schema_dir = Path(args.schema_dir or root / "docs" / "schemas")
    fixture_dir = Path(args.fixture_dir or root / "tests" / "fixtures" /
                       "schema4")

    errors = check_schema_files(schema_dir)
    errors.extend(validate_reference_documents(fixture_dir, schema_dir))
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("schema 4 files are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
