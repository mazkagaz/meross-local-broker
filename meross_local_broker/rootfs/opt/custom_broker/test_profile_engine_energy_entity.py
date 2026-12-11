"""Tests for the schema 4 energy entity module in the shared engine."""
from profile_engine.builtin import DEFAULT_ENTITY_MODULES


def test_energy_entity_module_is_registered():
    module = DEFAULT_ENTITY_MODULES.get("meross.energy", "2")

    assert module is not None
    assert [entity.key for entity in module.entities] == [
        "power", "voltage", "current", "consumption"]


def test_energy_v3_declares_optional_consumption():
    from profile_engine.builtin import DEFAULT_ENTITY_MODULES

    module = DEFAULT_ENTITY_MODULES.get("meross.energy", "3")
    assert module is not None
    consumption = next(
        item for item in module.entities if item.key == "consumption")
    assert consumption.optional is True
    assert module.composes[0].candidates[0].range == "^2"


def test_energy_v3_entity_defaults_include_names():
    from profile_engine.builtin import DEFAULT_ENTITY_MODULES

    module = DEFAULT_ENTITY_MODULES.get("meross.energy", "3")
    names = {entity.key: entity.defaults.get("name")
             for entity in module.entities}
    assert names == {
        "power": "Power", "voltage": "Voltage",
        "current": "Current", "consumption": "Energy",
    }
