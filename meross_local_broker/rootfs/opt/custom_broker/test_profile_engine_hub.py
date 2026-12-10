"""Contract checks for controlled hub subdevice discovery."""
from profile_engine import ProfileMeta, compile_profile
from profile_engine.runtime import DeviceRuntime
from profile_engine.builtin import DEFAULT_REGISTRY

HUB_NS = "Appliance.Hub.Sensor.All"


def _profile():
    return {
        "schema_version": 3,
        "profile": {"id": "test.hub", "version": "1"},
        "match": {"kind": "hub", "type": ["msh"]},
        "payloads": {
            "Appliance.System.Online": {
                "methods": ["GETACK", "PUSH"], "content": "state",
                "fields": {"online": {"type": "object"}},
            },
        },
        "entities": [],
        "subdevices": [{
            "name": "ms100", "match": {"type": ["ms1"]},
            "payloads": {
                HUB_NS: {"methods": ["GET", "GETACK", "PUSH"],
                         "content": "sensor_slow",
                         "fields": {"all": {"type": "array"}}},
            },
            "entities": [{"key": "temperature", "platform": "sensor",
                          "state": {"namespace": HUB_NS,
                                    "fields": {"value": "temperature.latest"}}}],
        }],
        "behavior": [{"name": "meross.hub", "version": "1"}],
    }


def test_hub_module_is_in_the_default_registry():
    assert DEFAULT_REGISTRY.get("meross.hub", "1") is not None


def test_hub_module_discovers_only_registered_templates():
    compiled = compile_profile(
        ProfileMeta("test.hub", "1", "test", None, None, _profile()))
    runtime = DeviceRuntime("hub1", compiled)

    assert runtime.dispatch(HUB_NS, "PUSH", {
        "all": [{"id": "s1", "ms1": {}}, {"id": "s2", "other": {}}],
    }) == 1
    assert "s1" in runtime.subdevices
    assert "s2" not in runtime.subdevices
