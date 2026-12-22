# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
"""Lint device profiles: schema, identities, namespaces and hubs.

Usage: python3 profile_lint.py [--schema PATH] PATH...
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import jsonschema
import yaml
from packaging.version import InvalidVersion, Version

DEFAULT_SCHEMA = Path(__file__).with_name("device_profiles") / "schema.json"
_PROFILE_LINT_PARENTS = Path(__file__).resolve().parents
_DOCS_SCHEMA_V4 = (
    _PROFILE_LINT_PARENTS[4] / "docs" / "schemas" / "profile-v4.schema.json"
    if len(_PROFILE_LINT_PARENTS) > 4
    else Path(__file__).with_name("__no_schema4__")
)
DEFAULT_SCHEMA_V4 = (
    _DOCS_SCHEMA_V4 if _DOCS_SCHEMA_V4.is_file()
    else Path(__file__).with_name("device_profiles") / "schema_v4.json"
)
DEFAULT_PROFILES = Path(__file__).with_name("device_profiles")
_ENGINE_REQUIREMENT_RE = re.compile(r"^\s*>=\s*([0-9][0-9A-Za-z.\-]*)\s*$")
_PROFILE_VERSION_RE = re.compile(r"^[0-9]{4}\.[0-9]{2}\.[0-9]+$")


def load_schema(path: Path) -> jsonschema.Draft202012Validator:
    schema = json.loads(path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def _check_entity_keys(entities: Iterable[dict], scope: str,
                       errors: List[str]) -> None:
    keys = set()
    for entity in entities:
        key = entity.get("key")
        if key in keys:
            errors.append(f"{scope}: duplicate entity key {key!r}")
        keys.add(key)


def _schema4_requires_engine(profile: Dict[str, Any]) -> bool:
    requirement = (profile.get("profile") or {}).get("requires_engine")
    if not isinstance(requirement, str):
        return False
    match = _ENGINE_REQUIREMENT_RE.fullmatch(requirement)
    if match is None:
        return False
    try:
        return Version(match.group(1)) >= Version("3.0")
    except InvalidVersion:
        return False


def _check_schema4_guards(filename: str, profile: Dict[str, Any],
                          errors: List[str]) -> None:
    if not _schema4_requires_engine(profile):
        errors.append(
            f"{filename}: schema 4 requires profile.requires_engine >=3.0")
    module_names = set()
    for module in profile.get("modules") or []:
        name = module.get("name")
        if name in module_names:
            errors.append(f"{filename}: duplicate module {name!r}")
        module_names.add(name)
    _check_entity_keys(profile.get("entities") or [], filename, errors)


def _check_scope(entities: Iterable[dict], payloads: Dict[str, Any],
                 scope: str, allow_subdevice: bool,
                 errors: List[str]) -> None:
    keys = set()
    for index, entity in enumerate(entities):
        key = entity.get("key")
        if key in keys:
            errors.append(f"{scope}: duplicate entity key {key!r}")
        keys.add(key)
        if entity.get("device") == "subdevice" and not allow_subdevice:
            errors.append(
                f"{scope}: entity {key!r} uses device=subdevice outside a "
                "subdevice template")
        state = entity.get("state") or {}
        namespace = state.get("namespace")
        if namespace and namespace not in payloads:
            errors.append(
                f"{scope}: entity {key!r} state namespace {namespace!r} is not "
                "declared in payloads")
        for command_name, command in (entity.get("commands") or {}).items():
            namespace = (command or {}).get("namespace")
            if namespace and namespace not in payloads:
                errors.append(
                    f"{scope}: entity {key!r} command {command_name!r} "
                    f"namespace {namespace!r} is not declared in payloads")


def _warn_legacy_content(filename: str, scope: str,
                         payloads: Dict[str, Any],
                         warnings: List[str]) -> None:
    """Keep legacy schema versions usable while content is adopted."""
    for namespace, payload in payloads.items():
        if isinstance(payload, dict) and "content" not in payload:
            warnings.append(
                f"{filename}:{scope}: {namespace} has no content; "
                "required for schema v3")


def lint_documents(
        documents: Iterable[Tuple[str, dict]],
        validator: jsonschema.Draft202012Validator,
        schema4_validator: jsonschema.Draft202012Validator | None = None,
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    profile_ids: Dict[str, str] = {}

    for filename, profile in documents:
        version = profile.get("schema_version", 1)
        selected = validator
        if version == 4:
            if schema4_validator is None:
                errors.append(
                    f"{filename}: schema 4 validator is not configured")
                continue
            selected = schema4_validator
        meta = profile.get("profile")
        if isinstance(meta, dict):
            profile_version = meta.get("version")
            if (isinstance(profile_version, str)
                    and not _PROFILE_VERSION_RE.fullmatch(profile_version)):
                errors.append(
                    f"{filename}: profile {meta.get('id')!r} version "
                    f"{profile_version!r} does not match YYYY.MM.rev")
        schema_errors = sorted(
            selected.iter_errors(profile), key=lambda item: list(item.path))
        if schema_errors:
            for item in schema_errors:
                path = "/".join(str(part) for part in item.path) or "<root>"
                errors.append(f"{filename}: schema {path}: {item.message}")
            continue

        profile_id = profile["profile"]["id"]
        if profile_id in profile_ids:
            errors.append(
                f"{filename}: duplicate profile id {profile_id!r} "
                f"(already in {profile_ids[profile_id]})")
        profile_ids[profile_id] = filename

        if version == 4:
            _check_schema4_guards(filename, profile, errors)
            _check_capability_payload_ownership(filename, profile, errors)
            subdevices = profile.get("subdevices") or []
            if subdevices and profile.get("match", {}).get(
                    "kind", "device") not in ("hub", "any"):
                errors.append(
                    f"{filename}: subdevices require match.kind hub or any")
            for index, subdevice in enumerate(subdevices):
                scope = f"{filename}:{profile_id}:subdevice[{index}]"
                _check_entity_keys(
                    subdevice.get("entities") or [], scope, errors)
            continue

        payloads = profile.get("payloads") or {}
        if profile.get("schema_version", 1) < 3:
            _warn_legacy_content(filename, profile_id, payloads, warnings)
        for index, subdevice in enumerate(profile.get("subdevices") or []):
            if profile.get("schema_version", 1) < 3:
                _warn_legacy_content(
                    filename, f"{profile_id}:subdevice[{index}]",
                    subdevice.get("payloads") or {}, warnings)
        _check_scope(profile.get("entities") or [], payloads,
                     f"{filename}:{profile_id}", False, errors)

        subdevices = profile.get("subdevices") or []
        if subdevices and profile.get("match", {}).get(
                "kind", "device") not in ("hub", "any"):
            errors.append(
                f"{filename}: subdevices require match.kind hub or any")
        for index, subdevice in enumerate(subdevices):
            scope = f"{filename}:{profile_id}:subdevice[{index}]"
            sub_payloads = dict(payloads)
            sub_payloads.update(subdevice.get("payloads") or {})
            _check_scope(subdevice.get("entities") or [], sub_payloads,
                         scope, True, errors)
            if not subdevice.get("match", {}).get("type"):
                errors.append(f"{scope}: missing match.type")

    return errors, warnings


def _check_capability_payload_ownership(filename: str, profile: dict,
                                         errors: List[str]) -> None:
    """Reject capability-owned namespaces redeclared in profile payloads."""
    if not profile.get("payloads"):
        return
    try:
        import profile_engine
        from profile_engine.builtin import DEFAULT_CAPABILITIES
    except ImportError:
        return
    abilities = set()
    for item in DEFAULT_CAPABILITIES.manifest():
        abilities.update(
            (item.get("requires") or {}).get("abilities", {}).get("all", []))
    data = dict(profile)
    pid = (data.get("profile") or {}).get("id") or filename
    compiled = profile_engine.compile_profile(
        profile_engine.ProfileMeta(
            id=str(pid), version=(data.get("profile") or {}).get("version"),
            source="lint", digest=None,
            requires_engine=(data.get("profile") or {}).get("requires_engine"),
            data=data,
        ), abilities)
    for error in compiled.errors:
        if "cannot be declared in profile payloads" in error:
            errors.append(f"{filename}: {error}")


def expand_paths(paths: List[str]) -> List[Path]:
    files: List[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.glob("*.yaml")))
            files.extend(sorted(path.glob("*.yml")))
        else:
            files.append(path)
    return files


def load_documents(files: Iterable[Path]) -> List[Tuple[str, dict]]:
    documents = []
    for path in files:
        with path.open(encoding="utf-8") as handle:
            documents.append((str(path), yaml.safe_load(handle)))
    return documents


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint Meross device profiles")
    parser.add_argument("paths", nargs="*", default=[str(DEFAULT_PROFILES)])
    parser.add_argument("--schema", default=str(DEFAULT_SCHEMA))
    parser.add_argument("--schema-v4", default=str(DEFAULT_SCHEMA_V4))
    args = parser.parse_args(argv)

    validator = load_schema(Path(args.schema))
    schema4_path = Path(args.schema_v4)
    schema4_validator = (
        load_schema(schema4_path) if schema4_path.is_file() else None)
    errors, warnings = lint_documents(
        load_documents(expand_paths(args.paths)), validator,
        schema4_validator)

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
