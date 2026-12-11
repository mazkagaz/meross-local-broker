#!/usr/bin/env python3
"""Generate or verify per-device EntitySpec fixtures.

The broker owns EntitySpec, entities and commands. Home Assistant unique_id
fixtures belong to the integration repository (option 1).
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List

import yaml

ROOT = Path(__file__).resolve().parents[1]
CUSTOM = ROOT / "meross_local_broker" / "rootfs" / "opt" / "custom_broker"
PROFILES = CUSTOM / "device_profiles"
FIXTURES = ROOT / "tests" / "fixtures" / "devices"
sys.path.insert(0, str(CUSTOM))

from profile_engine.compiler import compile_profile  # noqa: E402
from profile_engine.models import ProfileMeta  # noqa: E402


def _abilities(data: Dict[str, Any]) -> List[str]:
    match = data.get("match") or {}
    values: List[str] = list((match.get("abilities") or {}).get("all") or [])
    values.extend((match.get("abilities") or {}).get("any") or [])
    values.extend((data.get("payloads") or {}).keys())
    if data.get("schema_version") == 4:
        from profile_engine.builtin import DEFAULT_CAPABILITIES

        for item in DEFAULT_CAPABILITIES.manifest():
            values.extend(
                (item.get("requires") or {}).get("abilities", {}).get("all", []))
    return sorted(set(str(value) for value in values))


def _canonical(value: Any) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _iter_entities(compiled):
    for uid, entity in sorted(compiled.entities.items()):
        yield uid, None, entity
    for subdevice in sorted(compiled.subdevices, key=lambda item: item.uid):
        for uid, entity in sorted(subdevice.entities.items()):
            yield uid, subdevice.uid, entity


def _entity_payload(compiled) -> List[Dict[str, Any]]:
    entities = []
    for uid, subdevice_uid, entity in _iter_entities(compiled):
        item = asdict(entity)
        item["uid"] = uid
        item["subdevice"] = subdevice_uid
        entity_commands = {}
        for name, command in sorted(entity.commands.items()):
            entity_commands[name] = asdict(command)
        item["commands"] = entity_commands
        entities.append(item)
    return entities


def _commands_payload(compiled) -> Dict[str, Dict[str, Any]]:
    result: Dict[str, Dict[str, Any]] = {}
    for uid, subdevice_uid, entity in _iter_entities(compiled):
        key = f"{subdevice_uid}:{uid}" if subdevice_uid else uid
        result[key] = {
            name: asdict(command)
            for name, command in sorted(entity.commands.items())
        }
    return result


def build_fixture(profile_path: Path) -> Dict[str, str]:
    data = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    profile = data.get("profile") or {}
    profile_id = profile.get("id") or profile_path.stem
    meta = ProfileMeta(
        id=profile_id,
        version=profile.get("version"),
        source="bundled",
        digest=None,
        requires_engine=profile.get("requires_engine"),
        data=data,
    )
    abilities = _abilities(data)
    compiled = compile_profile(meta, abilities)
    if compiled.errors:
        raise ValueError(f"{profile_id}: " + "; ".join(compiled.errors))
    ability = {
        "status": "reported",
        "source": "profile-declaration",
        "abilities": abilities,
        "namespaces": sorted((data.get("payloads") or {}).keys()),
    }
    entities = _entity_payload(compiled)
    commands = _commands_payload(compiled)
    return {
        "meta.yaml": yaml.safe_dump(ability, sort_keys=True),
        "ability.json": _canonical(ability),
        "expected_entities.json": _canonical(entities),
        "expected_commands.json": _canonical(commands),
    }


def _fixture_dir(profile_id: str) -> Path:
    return FIXTURES / profile_id.replace(".", "_")


def write_fixtures(profiles: Iterable[Path]) -> List[str]:
    written = []
    for path in sorted(profiles):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        profile_id = (data.get("profile") or {}).get("id") or path.stem
        target = _fixture_dir(profile_id)
        target.mkdir(parents=True, exist_ok=True)
        for name, content in build_fixture(path).items():
            file = target / name
            file.write_text(content, encoding="utf-8")
        written.append(str(target))
    return written


def check_fixtures() -> List[str]:
    errors: List[str] = []
    if not FIXTURES.is_dir():
        return [f"missing fixture directory {FIXTURES}"]
    for profile_path in sorted(PROFILES.glob("*.yaml")):
        data = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
        profile_id = (data.get("profile") or {}).get("id") or profile_path.stem
        target = _fixture_dir(profile_id)
        try:
            expected = build_fixture(profile_path)
        except Exception as error:  # noqa: BLE001 - report each profile
            errors.append(f"{profile_id}: {error}")
            continue
        for name, content in expected.items():
            file = target / name
            if not file.is_file():
                errors.append(f"{target.name}: missing {name}")
                continue
            try:
                if name.endswith(".json"):
                    actual = json.loads(file.read_text(encoding="utf-8"))
                else:
                    actual = yaml.safe_load(file.read_text(encoding="utf-8"))
            except Exception as error:  # noqa: BLE001 - report each fixture
                errors.append(f"{target.name}/{name}: {error}")
                continue
            if actual != yaml.safe_load(content):
                errors.append(f"{target.name}/{name}: stale fixture")
    return errors


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    profiles = sorted(PROFILES.glob("*.yaml"))
    if args.write:
        for path in write_fixtures(profiles):
            print(f"wrote {path}")
        return 0
    errors = check_fixtures()
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if errors:
        return 1
    print("device fixtures are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
