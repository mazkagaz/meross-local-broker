#!/usr/bin/env python3
"""Tests for the generated engine manifest."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_engine_manifest as generator  # noqa: E402


class EngineManifestTest(unittest.TestCase):
    def test_manifest_is_deterministic(self):
        first = generator.render(generator.build_manifest())
        second = generator.render(generator.build_manifest())

        self.assertEqual(first, second)

    def test_manifest_contains_modules_and_contract_hashes(self):
        manifest = generator.build_manifest()

        self.assertEqual(manifest["schema"], 4)
        self.assertTrue(manifest["modules"])
        modules = {item["name"]: item for item in manifest["modules"]}
        capabilities = {item["name"]: item for item in manifest["capabilities"]}
        toggle = modules["meross.toggle"]["provides"]["entities"]
        assert toggle[0]["key"] == "switch"
        assert toggle[0]["platform"] == "switch"
        assert toggle[0]["defaults"] == {}
        energy = modules["meross.energy"]["provides"]["entities"]
        assert [item["key"] for item in energy] == [
            "power", "voltage", "current", "consumption"]
        for item in energy:
            assert item["platform"] == "sensor"
            assert isinstance(item["defaults"], dict)
        assert "meross.cap.onoff.togglex" in capabilities
        assert "meross.cap.energy.electricity" in capabilities
        for entry in manifest["modules"] + manifest["capabilities"]:
            self.assertIn("contract_hash", entry)
            self.assertEqual(len(entry["contract_hash"]), 64)
            published = dict(entry)
            expected = published.pop("contract_hash")
            self.assertEqual(
                generator.contract_hash(published), expected, entry["name"])

    def test_write_then_check(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "engine_manifest.json"
            manifest = generator.build_manifest()
            output.write_text(generator.render(manifest), encoding="utf-8")

            self.assertEqual(generator.check(output, manifest), [])

    def test_stale_manifest_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "engine_manifest.json"
            output.write_text("{}\n", encoding="utf-8")

            errors = generator.check(output, generator.build_manifest())

        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
