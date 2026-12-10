"""Contract checks for the built-in energy behavior module."""
from profile_engine import DEFAULT_REGISTRY, ProfileMeta, compile_profile
from profile_engine.runtime import DeviceRuntime

ELECTRICITY = "Appliance.Control.Electricity"


def _profile():
    return {
        "schema_version": 2,
        "profile": {"id": "test.energy", "version": "1"},
        "match": {"type": ["mss305"]},
        "payloads": {
            ELECTRICITY: {
                "methods": ["GETACK", "PUSH"],
                "fields": {
                    "electricity": {
                        "type": "object",
                        "fields": {"power": {"type": "number"}},
                    },
                },
            },
        },
        "entities": [{
            "key": "power", "platform": "sensor", "unit": "W",
            "device_class": "power",
            "state": {"namespace": ELECTRICITY,
                      "fields": {"value": "electricity.power"}},
        }],
        "behavior": [{
            "name": "meross.energy",
            "version": "1",
            "requires": {"abilities": [ELECTRICITY]},
            "options": {"source": "power"},
        }],
    }


def test_energy_module_is_in_the_default_registry():
    assert DEFAULT_REGISTRY.get("meross.energy", "1") is not None
    assert any(item["name"] == "meross.energy"
               for item in DEFAULT_REGISTRY.manifest())


def test_energy_module_creates_and_updates_energy():
    compiled = compile_profile(
        ProfileMeta("test.energy", "1", "test", None, None, _profile()),
        abilities=[ELECTRICITY],
    )
    assert compiled.errors == []
    assert {"energy_total", "energy_today", "energy_hour"} <= set(
        compiled.entities)

    runtime = DeviceRuntime("u1", compiled)
    assert runtime.dispatch(ELECTRICITY, "PUSH", {
        "electricity": {"power": 1000},
    }, sample_time=1_700_000_000) == 4
    assert runtime.entities["energy_total"].values["value"] == 0


def test_generic_mss_compiles_energy_through_the_module():
    import yaml
    from pathlib import Path
    from profile_engine import ProfileMeta, compile_profile

    data = yaml.safe_load((
        Path(__file__).with_name("device_profiles") / "mss.yaml").read_text())
    compiled = compile_profile(ProfileMeta(
        "meross.mss", data["profile"]["version"], "test", None, None, data),
        abilities=["Appliance.Control.ToggleX", ELECTRICITY])

    assert compiled.errors == []
    assert "energy_total" in compiled.entities
    assert compiled.modules == ("meross.energy@1",)
