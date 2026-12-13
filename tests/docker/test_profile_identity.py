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
from profiles import get_catalog  # noqa: E402


class ProfileIdentityTest(unittest.TestCase):
    def test_shipped_profiles_use_frozen_identities(self):
        catalog = get_catalog()
        self.assertFalse(catalog.errors)
        for profile_id, data in catalog.profiles.items():
            with self.subTest(profile=profile_id):
                compiled = compile_profile(ProfileMeta(
                    id=profile_id,
                    version=(data.get("profile") or {}).get("version"),
                    source="test",
                    digest=None,
                    requires_engine=None,
                    data=data,
                ), None)
                self.assertEqual(compiled.errors, [], profile_id)
                uids = set()
                for entity in compiled.entities.values():
                    self.assertNotIn(profile_id, entity.uid)
                    self.assertNotIn("energy:", entity.uid)
                    self.assertTrue(
                        entity.uid.startswith(f"{entity.platform}:{entity.key}"))
                    self.assertNotIn(entity.uid, uids)
                    uids.add(entity.uid)
                for template in compiled.subdevices:
                    self.assertTrue(template.uid.startswith("subdevice:"))


if __name__ == "__main__":
    unittest.main()
