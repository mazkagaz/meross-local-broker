"""Tests for the schema 4 energy entity module in the shared engine."""
from profile_engine.builtin import DEFAULT_ENTITY_MODULES


def test_energy_entity_module_is_registered():
    module = DEFAULT_ENTITY_MODULES.get("meross.energy", "2")

    assert module is not None
    assert [entity.key for entity in module.entities] == [
        "power", "voltage", "current", "consumption"]
