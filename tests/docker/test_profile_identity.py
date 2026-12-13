#!/usr/bin/env python3
"""Functional check for profile-independent entity identities."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CUSTOM = ROOT / "meross_local_broker" / "rootfs" / "opt" / "custom_broker"
sys.path.insert(0, str(CUSTOM))

from profile_engine import ProfileMeta, compile_profile  # noqa: E402


def _profile():
    return {
        "schema_version": 3,
        "profile": {"id": "test.identity", "version": "1"},
        "match": {"type": ["mss310"]},
        "payloads": {
            "Appliance.Control.ToggleX": {
                "methods": ["GETACK", "PUSH"], "content": "control",
                "fields": {},
            },
            "Appliance.Control.Electricity": {
                "methods": ["GETACK", "PUSH"], "content": "sensor_fast",
                "fields": {},
            },
        },
        "entities": [{
            "key": "switch", "platform": "switch", "channel": 0,
            "state": {
                "namespace": "Appliance.Control.ToggleX",
                "fields": {"onoff": "togglex[0].onoff"},
            },
        }, {
            "key": "power", "platform": "sensor", "channel": 0,
            "state": {
                "namespace": "Appliance.Control.Electricity",
                "fields": {"value": "power"},
            },
        }],
        "energy": {
            "source": "power",
            "total": {"key": "energy_total"},
            "today": {"key": "energy_today"},
            "hour": {"key": "energy_hour"},
        },
    }


class ProfileIdentityTest(unittest.TestCase):
    def test_compiled_identities_are_frozen(self):
        compiled = compile_profile(ProfileMeta(
            id="test.identity", version="1", source="test", digest=None,
            requires_engine=None, data=_profile(),
        ))
        self.assertEqual(compiled.errors, [])
        self.assertEqual(compiled.entities["switch"].uid, "switch:switch:0")
        self.assertEqual(compiled.entities["power"].uid, "sensor:power:0")
        for key in ("energy_total", "energy_today", "energy_hour"):
            self.assertEqual(
                compiled.entities[key].uid,
                f"sensor:{key}:0:{key}")
        for entity in compiled.entities.values():
            self.assertNotIn("test.identity", entity.uid)
            self.assertNotIn("energy:", entity.uid)


if __name__ == "__main__":
    unittest.main()
