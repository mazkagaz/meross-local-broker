#!/usr/bin/env python3
"""Tests for broker EntitySpec device fixtures."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_device_fixtures as fixtures  # noqa: E402


class DeviceFixturesTest(unittest.TestCase):
    def test_build_fixture_contains_entities_and_commands(self):
        content = fixtures.build_fixture(fixtures.PROFILES / "mss310.yaml")

        self.assertIn("expected_entities.json", content)
        self.assertIn("expected_commands.json", content)
        self.assertIn("switch", content["expected_commands.json"])
        self.assertNotIn("expected_unique_ids.json", content)

    def test_hub_fixture_includes_subdevices(self):
        content = fixtures.build_fixture(fixtures.PROFILES / "msh300.yaml")
        entities = json.loads(content["expected_entities.json"])

        self.assertTrue(any(entity.get("subdevice") for entity in entities))

    def test_repository_fixtures_are_valid(self):
        self.assertEqual(fixtures.check_fixtures(), [])

    def test_missing_fixture_file_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "meross_test"
            target.mkdir()
            (target / "ability.json").write_text("{}", encoding="utf-8")
            original = fixtures.FIXTURES
            fixtures.FIXTURES = root
            try:
                errors = fixtures.check_fixtures()
            finally:
                fixtures.FIXTURES = original

        self.assertTrue(any("missing meta.yaml" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
