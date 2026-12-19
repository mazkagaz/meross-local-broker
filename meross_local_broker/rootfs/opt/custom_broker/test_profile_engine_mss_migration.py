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
        for field in ("capabilities", "requires"):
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


def test_generic_mss_optional_energy_parity():
    v3_data = yaml.safe_load((PROFILES / "mss.yaml").read_text(encoding="utf-8"))
    v4_data = {
        "schema_version": 4,
        "profile": {"id": "meross.mss.v4s", "version": "1",
                    "requires_engine": ">=3.4.0"},
        "match": {"type": ["mss"]},
        "entities": [
            {"key": "switch", "platform": "switch", "channel": 0},
            {"key": "power", "platform": "sensor", "channel": 0,
             "legacy_classifiers": ["power", "W"]},
            {"key": "voltage", "platform": "sensor", "channel": 0,
             "legacy_classifiers": ["voltage", "V"]},
            {"key": "current", "platform": "sensor", "channel": 0,
             "legacy_classifiers": ["current", "A"]},
            {"key": "consumption", "platform": "sensor", "channel": 0,
             "legacy_classifiers": ["consumption", "kWh"]},
        ],
        "modules": [
            {"name": "meross.toggle", "version": "3", "options": {
                "entity": "switch",
                "capabilities": {"onoff": {
                    "select": "meross.cap.onoff.togglex",
                    "options": {"payload_shape": "object"},
                }},
            }},
            {"name": "meross.energy", "version": "3", "optional": True,
             "options": {"source": "power", "capabilities": {
                 "electricity": {
                     "select": "meross.cap.energy.electricity",
                 },
             }}},
        ],
    }
    abilities = ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"]
    v3 = compile_profile(ProfileMeta(
        id=v3_data["profile"]["id"], version=v3_data["profile"].get("version"),
        source="test", digest=None, requires_engine=None, data=v3_data),
        abilities)
    v4 = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=v4_data), abilities)
    assert v4.errors == []
    assert set(v4.entities) == set(v3.entities)
    assert {key: e.uid for key, e in v4.entities.items()} == {
        key: e.uid for key, e in v3.entities.items()}
    assert v4.energy == v3.energy
    # Écart connu et accepté, voir spec/décision 2026-12-19 : le bloc
    # d'énergie v4 conserve channel = canal de la source, tandis que le
    # behavior v1 de mss.yaml laisse channel=None.
    for key in ("energy_total", "energy_today", "energy_hour"):
        assert v3.entities[key].channel is None
        assert v4.entities[key].channel == 0

    without = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=v4_data),
        ["Appliance.Control.ToggleX"])
    assert without.errors == []
    assert set(without.entities) == {"switch"}
    assert without.energy is None
