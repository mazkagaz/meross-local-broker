"""Schema 3 / schema 4 parity for the M3 family fixtures."""
from dataclasses import asdict
from pathlib import Path

import yaml

from profile_engine import ProfileMeta, compile_profile

ROOT = Path(__file__).with_name("device_profiles")
M3 = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "m3"

CASES = (
    ("msl610", "msl610_v4.yaml",
     ["Appliance.Control.Light", "Appliance.Control.ToggleX"]),
    ("mrs100", "mrs100_v4.yaml",
     ["Appliance.RollerShutter.State", "Appliance.Control.Light"]),
    ("mts200", "mts200_v4.yaml",
     ["Appliance.Control.Thermostat.Mode"]),
    ("mts300", "mts300_v4.yaml",
     ["Appliance.Control.Thermostat.Mode"]),
    ("garage", "garage_v4.yaml", ["Appliance.GarageDoor.State"]),
    ("msh300", "msh300_v4.yaml", ["Appliance.System.Online"]),
)


def _compile(path, abilities):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    meta = ProfileMeta(
        id=data["profile"]["id"], version=data["profile"].get("version"),
        source="test", digest=None,
        requires_engine=data["profile"].get("requires_engine"), data=data)
    return compile_profile(meta, abilities)


def _entities(container):
    result = {}
    entities = getattr(container, "entities", container)
    for key, entity in entities.items():
        item = asdict(entity)
        for field in ("capabilities", "requires"):
            item.pop(field, None)
        result[key] = item
    return result


def _subdevices(compiled):
    return [
        (template.uid, template.name, template.match, _entities(template))
        for template in compiled.subdevices
    ]


def test_m3_family_parity():
    for stem, v4_name, abilities in CASES:
        v3 = _compile(ROOT / f"{stem}.yaml", abilities)
        v4 = _compile(M3 / v4_name, abilities)
        assert v4.errors == []
        assert _entities(v3) == _entities(v4), v4_name
        assert _subdevices(v3) == _subdevices(v4), v4_name
