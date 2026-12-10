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
