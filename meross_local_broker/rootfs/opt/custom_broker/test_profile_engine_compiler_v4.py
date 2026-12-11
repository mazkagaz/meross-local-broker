"""Tests for the schema 4 pilot compiler in the shared engine."""
from profile_engine import ProfileMeta, compile_profile


def _profile():
    return ProfileMeta(
        id="meross.mss310",
        version="1",
        source="test",
        digest=None,
        requires_engine=">=3.0",
        data={
            "schema_version": 4,
            "profile": {
                "id": "meross.mss310",
                "version": "1",
                "requires_engine": ">=3.0",
            },
            "match": {"kind": "device", "type": ["mss310"]},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{
                "name": "meross.toggle",
                "version": "2",
                "options": {"entity": "switch"},
            }],
        },
    )


def test_schema4_compiles_toggle_entity():
    compiled = compile_profile(_profile(), ["Appliance.Control.ToggleX"])

    assert compiled.errors == []
    entity = compiled.entities["switch"]
    assert entity.state.namespace == "Appliance.Control.ToggleX"
    assert entity.state.fields["onoff"].path == "togglex[0].onoff"
    assert entity.commands["turn_on"].payload["togglex"]["onoff"] == 1


def test_schema4_requires_ability():
    compiled = compile_profile(_profile(), [])

    assert compiled.entities == {}
    assert any("no capability selected" in error for error in compiled.errors)


def test_m3_light_builder_compiles_light_and_movement():
    import yaml
    from pathlib import Path
    from profile_engine import ProfileMeta, compile_profile

    root = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "m3"
    data = yaml.safe_load((root / "msl610_v4.yaml").read_text(encoding="utf-8"))
    compiled = compile_profile(ProfileMeta(
        id=data["profile"]["id"], version="1", source="test",
        digest=None, requires_engine=data["profile"]["requires_engine"],
        data=data), ["Appliance.Control.Light", "Appliance.Control.ToggleX"])
    assert compiled.errors == []
    light = compiled.entities["light"]
    assert light.state.fields["brightness"].path == "light.luminance"
    assert light.movement.fields["onoff"].path == "onoff"


def test_m3_family_builder_compiles_without_abilities():
    from profile_engine import ProfileMeta, compile_profile

    data = {
        "schema_version": 4,
        "profile": {"id": "test.light", "version": "1",
                    "requires_engine": ">=3.2"},
        "match": {"type": ["msl610"]},
        "payloads": {
            "Appliance.Control.Light": {
                "x-allow-overlap": "Legacy v4 fixture.",
                "methods": ["SET", "SETACK", "PUSH"],
                "content": "control", "fields": {}},
            "Appliance.Control.ToggleX": {
                "x-allow-overlap": "Legacy v4 fixture.",
                "methods": ["SET", "SETACK", "PUSH"],
                "content": "control", "fields": {}},
        },
        "entities": [{"key": "light", "platform": "light", "channel": 0}],
        "modules": [{"name": "meross.light", "version": "2",
                     "options": {"entity": "light"}}],
    }
    compiled = compile_profile(ProfileMeta(
        id="test.light", version="1", source="test", digest=None,
        requires_engine=">=3.2", data=data), [])
    assert compiled.errors == []
    assert "light" in compiled.entities
