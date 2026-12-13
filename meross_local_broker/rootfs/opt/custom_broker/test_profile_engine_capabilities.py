"""Tests for shared schema 4 capability definitions."""
import hashlib
import json
from pathlib import Path

import jsonschema

from profile_engine.capabilities import CapabilityRegistry
from profile_engine.onoff import TOGGLEX_ONOFF


def test_togglex_capability_manifest():
    manifest = TOGGLEX_ONOFF.manifest()

    assert manifest["name"] == "meross.cap.onoff.togglex"
    assert "onoff" in manifest["provides"]["fields"]
    assert len(manifest["contract_hash"]) == 64


def test_togglex_parse_and_build():
    assert TOGGLEX_ONOFF.parse({"togglex": {"onoff": 1}}) == {"onoff": 1}
    assert TOGGLEX_ONOFF.build("turn_off", channel=2) == {
        "togglex": {"channel": 2, "onoff": 0}}


def test_entity_module_registry():
    from profile_engine.builtin import DEFAULT_ENTITY_MODULES

    assert DEFAULT_ENTITY_MODULES.get("meross.toggle", "2") is not None
    assert DEFAULT_ENTITY_MODULES.get("meross.energy", "2") is not None
    assert any(item["name"] == "meross.toggle" for item in DEFAULT_ENTITY_MODULES.manifest())


def test_m3_family_capabilities_and_modules_are_registered():
    from profile_engine.builtin import DEFAULT_CAPABILITIES, DEFAULT_ENTITY_MODULES

    assert DEFAULT_CAPABILITIES.find("meross.cap.light.light", "^1") is not None
    assert DEFAULT_CAPABILITIES.find("meross.cap.cover.rollershutter", "^1") is not None
    for name in ("meross.light", "meross.cover", "meross.thermostat",
                 "meross.garage", "meross.hub"):
        assert DEFAULT_ENTITY_MODULES.get(name, "2") is not None


def test_toggle_v3_uses_the_v2_togglex_capability():
    from profile_engine.builtin import DEFAULT_ENTITY_MODULES

    module = DEFAULT_ENTITY_MODULES.get("meross.toggle", "3")
    assert module is not None
    assert module.min_engine == ">=3.3"
    assert module.composes[0].candidates[0].range == "^2"


def test_toggle_v3_exposes_capability_metadata():
    import yaml
    from pathlib import Path
    from profile_engine import ProfileMeta, compile_profile

    path = Path(__file__).with_name("device_profiles") / "mss110_v4s.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    compiled = compile_profile(ProfileMeta(
        id=data["profile"]["id"], version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data),
        ["Appliance.Control.ToggleX"])
    assert compiled.errors == []
    assert compiled.entities["switch"].capabilities == {
        "onoff": {"type": "integer", "values": [0, 1]}}


def test_engine_manifest_preserves_entity_contracts():
    from profile_engine.manifest import build_engine_manifest

    modules = {item["name"]: item for item in build_engine_manifest()["modules"]}
    entities = modules["meross.toggle"]["provides"]["entities"]
    assert entities[0] == {
        "key": "switch", "platform": "switch", "defaults": {}}
    for module in modules.values():
        for entity in module["provides"]["entities"]:
            assert set(("key", "platform", "defaults")) <= set(entity)


def test_contract_hashes_recompute_from_published_entries():
    from profile_engine.manifest import build_engine_manifest

    manifest = build_engine_manifest()
    for entry in manifest["modules"] + manifest["capabilities"]:
        published = dict(entry)
        expected = published.pop("contract_hash")
        body = json.dumps(
            published, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False).encode("utf-8")
        assert hashlib.sha256(body).hexdigest() == expected


REPO = Path(__file__).resolve().parents[4]
SCHEMAS = REPO / "docs" / "schemas"


def _validator(name):
    return jsonschema.Draft202012Validator(
        json.loads((SCHEMAS / name).read_text(encoding="utf-8")))


def test_generated_manifests_match_the_json_schemas():
    from profile_engine.manifest import build_engine_manifest

    manifest = build_engine_manifest()
    module_validator = _validator("module-v1.schema.json")
    capability_validator = _validator("capability-v1.schema.json")
    for entry in manifest["modules"]:
        assert list(module_validator.iter_errors(entry)) == [], entry["name"]
    for entry in manifest["capabilities"]:
        assert list(capability_validator.iter_errors(entry)) == [], entry["name"]


def test_module_manifest_exposes_quirks():
    from profile_engine.builtin import DEFAULT_ENTITY_MODULES
    for module in DEFAULT_ENTITY_MODULES.manifest():
        assert isinstance(module["quirks"], list)
