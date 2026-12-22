#!/usr/bin/env python3
"""Tests for the schema 4 JSON-schema checker."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUSTOM = ROOT / "meross_local_broker" / "rootfs" / "opt" / "custom_broker"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(CUSTOM))
import check_json_schemas as checker  # noqa: E402
from profile_engine.manifest import build_engine_manifest  # noqa: E402


class CheckJsonSchemasTest(unittest.TestCase):
    def profile(self):
        return {
            "schema_version": 4,
            "profile": {
                "id": "test.schema4",
                "version": "2026.12.0",
                "requires_engine": ">=3.0",
            },
            "match": {"kind": "device", "type": ["test"]},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{
                "name": "meross.toggle",
                "version": "2",
                "options": {"entity": "switch"},
            }],
        }

    def test_reference_documents_are_valid(self):
        self.assertEqual(checker.check_schema_files(), [])
        self.assertEqual(checker.validate_reference_documents(), [])

    def test_profile_requires_engine_is_mandatory(self):
        document = self.profile()
        document["profile"].pop("requires_engine")

        errors = checker.validate_profile(document)

        self.assertTrue(any("requires_engine" in error for error in errors))

    def test_profile_requires_engine_must_be_at_least_3(self):
        document = self.profile()
        document["profile"]["requires_engine"] = ">=2.8"

        errors = checker.validate_profile(document)

        self.assertIn("profile.requires_engine must be >=3.0", errors)

    def test_capability_cannot_provide_an_entity(self):
        document = {
            "name": "meross.cap.onoff.togglex",
            "version": "1.0.0",
            "kind": "capability",
            "provides": {"entities": [{"key": "switch"}]},
        }

        errors = checker.validate_capability(document)

        self.assertTrue(errors)

    def test_invalid_schema_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.schema.json"
            path.write_text(json.dumps({"type": "not-a-type"}),
                            encoding="utf-8")

            errors = checker.check_schema_files(Path(directory))

        self.assertTrue(errors)

    def test_generated_manifests_match_the_contract_schemas(self):
        manifest = build_engine_manifest()
        for entry in manifest["modules"]:
            self.assertEqual(
                checker.validate_module(entry), [], entry["name"])
        for entry in manifest["capabilities"]:
            self.assertEqual(
                checker.validate_capability(entry), [], entry["name"])
        self.assertEqual(checker.validate_engine_manifest(manifest), [])


if __name__ == "__main__":
    unittest.main()
