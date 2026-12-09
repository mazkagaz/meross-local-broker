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


def test_thermostat_calendar_reads_schedule():
    from datetime import datetime, timezone
    from profile_engine.runtime import DeviceRuntime

    data = _profile()
    data["behavior"][0]["options"]["calendar"] = True
    compiled = compile_profile(
        ProfileMeta("test.thermostat", "1", "test", None, None, data))
    assert compiled.errors == []
    assert "schedule" in compiled.entities

    runtime = DeviceRuntime("u1", compiled)
    runtime.dispatch("Appliance.Control.Thermostat.Schedule", "PUSH", {
        "mon": [[60, 210]],
    })
    thermostat = next(
        item for item in runtime.module_runtimes
        if hasattr(item, "calendar_events"))
    start = datetime(2026, 1, 5, tzinfo=timezone.utc)
    events = thermostat.calendar_events(start, start.replace(hour=23))
    assert events[0].summary == "21 °C"
    assert events[0].uid == "mon#0"
