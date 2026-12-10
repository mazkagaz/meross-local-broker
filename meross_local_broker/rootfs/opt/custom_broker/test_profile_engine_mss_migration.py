"""Schema 3 / schema 4 EntitySpec parity for MSS profiles."""
from dataclasses import asdict

import yaml

from profile_engine import ProfileMeta, compile_profile

PROFILES = __import__("pathlib").Path(__file__).with_name("device_profiles")


def _compile(name, abilities):
    data = yaml.safe_load((PROFILES / name).read_text(encoding="utf-8"))
    meta = ProfileMeta(
        id=data["profile"]["id"], version=data["profile"].get("version"),
        source="test", digest=None,
        requires_engine=data["profile"].get("requires_engine"), data=data)
    return compile_profile(meta, abilities)


def _normalized(compiled):
    result = {}
    for key, entity in compiled.entities.items():
        item = asdict(entity)
        for field in ("uid", "capabilities", "requires"):
            item.pop(field, None)
        result[key] = item
    return result


def _assert_parity(v3_name, v4_name, abilities):
    v3 = _compile(v3_name, abilities)
    v4 = _compile(v4_name, abilities)
    assert _normalized(v3) == _normalized(v4)
    assert v3.energy == v4.energy


def test_mss310_schema3_schema4_parity():
    _assert_parity(
        "mss310.yaml", "mss310_v4.yaml",
        ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])


def test_mss305_schema3_schema4_parity():
    _assert_parity(
        "mss305.yaml", "mss305_v4.yaml",
        ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])


def test_mss110_schema3_schema4_parity_without_energy():
    v3 = _compile("mss.yaml", ["Appliance.Control.ToggleX"])
    v4 = _compile("mss110_v4.yaml", ["Appliance.Control.ToggleX"])
    assert _normalized(v3) == _normalized(v4)
    assert set(v4.entities) == {"switch"}
    assert v4.energy is None
