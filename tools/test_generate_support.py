#!/usr/bin/env python3
"""Unit tests for the SUPPORT validation-table generator."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_support  # noqa: E402

DOC = """**Last verified:** old
<!-- BEGIN DEVICE TABLE -->
old
<!-- END DEVICE TABLE -->
<!-- BEGIN PROFILE TABLE -->
old
<!-- END PROFILE TABLE -->
"""
DOC_FR = """**Dernière vérification :** old
<!-- BEGIN DEVICE TABLE -->
old
<!-- END DEVICE TABLE -->
<!-- BEGIN PROFILE TABLE -->
old
<!-- END PROFILE TABLE -->
"""


class GenerateSupportTest(unittest.TestCase):
    def registry(self, status="validated"):
        return {
            "last_verified": "2026-12-05",
            "devices": [{
                "model": "TEST",
                "family_en": "TEST (plugs)",
                "family_fr": "TEST (prises)",
                "category_en": "Plugs",
                "category_fr": "Prises",
                "profile": True,
                "status": status,
                "firmware": "1.2.3",
                "issue": 45,
            }],
        }

    def test_renders_hardware_profile_and_issue_link(self):
        output = generate_support.render_document(
            DOC, self.registry(), "en", [("meross.test", "test")])
        self.assertIn("**Last verified:** 2026-12-05", output)
        self.assertIn("TEST (plugs)", output)
        self.assertIn("| Yes", output)
        self.assertIn("Validated (firmware 1.2.3)", output)
        self.assertIn("issues/45", output)
        self.assertIn("| meross.test", output)

    def test_renders_french_labels(self):
        output = generate_support.render_document(
            DOC_FR, self.registry("in_progress"), "fr",
            [("meross.test", "test")])
        self.assertIn("TEST (prises)", output)
        self.assertIn("En cours", output)
        self.assertIn("| Oui", output)
        self.assertIn("| Profil", output)

    def test_rejects_unknown_status(self):
        with self.assertRaises(ValueError):
            generate_support.render_document(
                DOC, self.registry("bogus"), "en", [])

    def test_rejects_missing_category(self):
        registry = self.registry()
        del registry["devices"][0]["category_en"]
        with self.assertRaises(ValueError):
            generate_support.render_document(DOC, registry, "en", [])


if __name__ == "__main__":
    unittest.main()
