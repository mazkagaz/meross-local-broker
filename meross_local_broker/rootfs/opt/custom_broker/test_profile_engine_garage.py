"""Contract checks for the garage configuration module."""
import yaml
from pathlib import Path
from profile_engine import ProfileMeta, compile_profile
from profile_engine.builtin import DEFAULT_REGISTRY

GARAGE = "Appliance.GarageDoor.State"


def _profile():
    data = yaml.safe_load((
        Path(__file__).with_name("device_profiles") / "garage.yaml").read_text())
    data["behavior"] = [{
        "name": "meross.garage", "version": "1",
        "options": {"configuration": True},
    }]
    return data


def test_garage_module_is_in_the_default_registry():
    assert DEFAULT_REGISTRY.get("meross.garage", "1") is not None


def test_garage_module_adds_configuration_entities():
    data = _profile()
    compiled = compile_profile(
        ProfileMeta("meross.garage", data["profile"]["version"],
                    "test", None, None, data),
        abilities=[GARAGE],
    )

    assert compiled.errors == []
    assert {"buzzer", "door_enable", "signal_duration"} <= set(
        compiled.entities)
