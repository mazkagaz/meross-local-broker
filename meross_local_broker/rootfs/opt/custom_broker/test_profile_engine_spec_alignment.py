"""Spec alignment checks for capability payloads and module defaults."""
from dataclasses import asdict
from pathlib import Path

import yaml

from profile_engine import ProfileMeta, compile_profile
from profile_engine.builtin import DEFAULT_CAPABILITIES, DEFAULT_ENTITY_MODULES

PROFILES = Path(__file__).with_name("device_profiles")


def _compile(name, abilities):
    data = yaml.safe_load((PROFILES / name).read_text(encoding="utf-8"))
    return compile_profile(ProfileMeta(
        id=data["profile"]["id"], version=data["profile"].get("version"),
        source="test", digest=None,
        requires_engine=data["profile"].get("requires_engine"), data=data,
    ), abilities)


def _normalized(compiled):
    result = {}
    for key, entity in compiled.entities.items():
        item = asdict(entity)
        for field in ("uid", "capabilities", "requires"):
            item.pop(field, None)
        result[key] = item
    return result


def test_capability_v2_owns_payloads():
    capability = DEFAULT_CAPABILITIES.find(
        "meross.cap.cover.rollershutter", "^2")
    assert capability is not None
    assert "Appliance.RollerShutter.State" in capability.payloads
    assert "payloads" in capability.contract()


def test_module_v3_manifest_exposes_defaults():
    module = DEFAULT_ENTITY_MODULES.get("meross.cover", "3")
    assert module is not None
    entities = module.manifest()["provides"]["entities"]
    position = next(item for item in entities if item["key"] == "position")
    assert position["defaults"]["unit"] == "%"


def test_slim_profiles_keep_schema3_entities():
    cases = (
        ("msl610.yaml", "msl610_v4s.yaml",
         ["Appliance.Control.Light", "Appliance.Control.ToggleX"]),
        ("mrs100.yaml", "mrs100_v4s.yaml",
         ["Appliance.RollerShutter.State", "Appliance.RollerShutter.Position",
          "Appliance.RollerShutter.Config", "Appliance.RollerShutter.Adjust",
          "Appliance.Control.Light"]),
    )
    for v3_name, v4_name, abilities in cases:
        v3 = _compile(v3_name, abilities)
        v4 = _compile(v4_name, abilities)
        assert v4.errors == []
        assert _normalized(v3) == _normalized(v4)


def test_profile_payload_cannot_redeclare_capability_namespace():
    data = yaml.safe_load(
        (PROFILES / "mrs100_v4s.yaml").read_text(encoding="utf-8"))
    data["payloads"] = {
        "Appliance.RollerShutter.Position": {
            "methods": ["GETACK", "PUSH"],
            "content": "control",
            "fields": {},
        },
    }
    compiled = compile_profile(ProfileMeta(
        id="test.overlap", version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data), [
            "Appliance.RollerShutter.State",
            "Appliance.RollerShutter.Position",
            "Appliance.RollerShutter.Config",
            "Appliance.RollerShutter.Adjust", "Appliance.Control.Light",
        ])
    assert any("cannot be declared in profile payloads" in error
               for error in compiled.errors)
