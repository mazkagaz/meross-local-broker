"""Contract checks for the built-in thermostat behavior module."""
from profile_engine import ProfileMeta, compile_profile

MODE = "Appliance.Control.Thermostat.Mode"


def _profile():
    return {
        "schema_version": 2,
        "profile": {"id": "test.thermostat", "version": "1"},
        "match": {"type": ["mts2"]},
        "payloads": {
            MODE: {
                "methods": ["GET", "SET", "GETACK", "PUSH"],
                "fields": {
                    "mode": {"type": "array", "items": {
                        "type": "object", "fields": {
                            "channel": {"type": "integer"},
                            "onoff": {"type": "integer"},
                            "mode": {"type": "integer"},
                            "state": {"type": "integer"},
                            "currentTemp": {"type": "integer"},
                            "targetTemp": {"type": "integer"},
                            "min": {"type": "integer"},
                            "max": {"type": "integer"},
                        },
                    }},
                },
            },
        },
        "entities": [],
        "behavior": [{
            "name": "meross.thermostat",
            "version": "1",
            "options": {"family": "mts200"},
        }],
    }


def test_thermostat_module_creates_climate_entity():
    compiled = compile_profile(
        ProfileMeta("test.thermostat", "1", "test", None, None, _profile()))

    assert compiled.errors == []
    assert "climate" in compiled.entities
    assert compiled.entities["climate"].state.namespace == MODE
