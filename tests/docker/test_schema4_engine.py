#!/usr/bin/env python3
"""Functional check for the schema 4 pilot compiler.

Runs outside the unit suite and inside the Docker E2E environment, so the
shared engine is exercised with the same Python/dependency set as the broker.
"""
from __future__ import annotations

import sys
import unittest

import yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CUSTOM = ROOT / "meross_local_broker" / "rootfs" / "opt" / "custom_broker"
sys.path.insert(0, str(CUSTOM))

from profile_engine import ProfileMeta, compile_profile  # noqa: E402


class Schema4EngineTest(unittest.TestCase):
    def test_pilot_profile_compiles(self):
        data = {
            "schema_version": 4,
            "profile": {
                "id": "meross.schema4.pilot",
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
        }
        profile = ProfileMeta(
            id="meross.schema4.pilot",
            version="1",
            source="test",
            digest=None,
            requires_engine=">=3.0",
            data=data,
        )

        compiled = compile_profile(profile, ["Appliance.Control.ToggleX"])

        self.assertEqual(compiled.errors, [])
        entity = compiled.entities["switch"]
        self.assertEqual(entity.state.namespace, "Appliance.Control.ToggleX")
        self.assertEqual(
            entity.commands["turn_on"].payload["togglex"]["onoff"], 1)

    def _load(self, name, abilities):
        data = yaml.safe_load(
            (CUSTOM / "device_profiles" / name).read_text(encoding="utf-8"))
        profile = ProfileMeta(
            id=data["profile"]["id"],
            version=data["profile"].get("version"),
            source="test",
            digest=None,
            requires_engine=data["profile"].get("requires_engine"),
            data=data,
        )
        return compile_profile(profile, abilities)

    def test_mss310_profile_compiles_energy(self):
        compiled = self._load(
            "mss310_v4.yaml",
            ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
        self.assertEqual(compiled.errors, [])
        self.assertEqual(
            set(compiled.entities),
            {"switch", "power", "voltage", "current", "consumption",
             "energy_total", "energy_today", "energy_hour"})
        self.assertIsNotNone(compiled.energy)

    def test_mss305_profile_compiles_without_consumption(self):
        compiled = self._load(
            "mss305_v4.yaml",
            ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
        self.assertEqual(compiled.errors, [])
        self.assertNotIn("consumption", compiled.entities)
        self.assertIn("energy_total", compiled.entities)

    def test_mss110_profile_has_no_energy(self):
        compiled = self._load(
            "mss110_v4.yaml", ["Appliance.Control.ToggleX"])
        self.assertEqual(compiled.errors, [])
        self.assertEqual(set(compiled.entities), {"switch"})
        self.assertIsNone(compiled.energy)


if __name__ == "__main__":
    unittest.main()
