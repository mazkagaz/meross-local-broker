"""Tests for schema 4 energy capabilities in the shared engine."""
from profile_engine.energy_caps import ELECTRICITY, ELECTRICITYX


def test_electricity_capability_manifest():
    manifest = ELECTRICITY.manifest()

    assert manifest["name"] == "meross.cap.energy.electricity"
    assert manifest["provides"]["fields"]["power"]["unit"] == "W"
    assert manifest["state"]["fields"]["voltage"]["scale"] == 0.1


def test_electricityx_capability_manifest():
    manifest = ELECTRICITYX.manifest()

    assert manifest["name"] == "meross.cap.energy.electricityx"
    assert manifest["priority"] == 20
