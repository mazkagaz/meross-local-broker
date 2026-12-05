#!/usr/bin/env python3
"""Unit tests for the SUPPORT validation-table generator."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_support  # noqa: E402


class GenerateSupportTest(unittest.TestCase):
    def registry(self, status="validated"):
        return {
            "last_verified": "2026-12-05",
            "devices": [{
                "model": "TEST",
                "family_en": "TEST (plugs)",
                "family_fr": "TEST (prises)",
                "status": status,
                "firmware": "1.2.3",
                "issue": 45,
            }],
        }

    def test_renders_status_and_issue_link(self):
        text = "**Last verified:** old\n<!-- BEGIN DEVICE TABLE -->\nold\n<!-- END DEVICE TABLE -->"
        output = generate_support.render_document(
            text, self.registry(), "en")
        self.assertIn("**Last verified:** 2026-12-05", output)
        self.assertIn("TEST (plugs)", output)
        self.assertIn("validated on firmware 1.2.3", output)
        self.assertIn("issues/45", output)

    def test_renders_french_labels(self):
        text = "**Dernière vérification :** old\n<!-- BEGIN DEVICE TABLE -->\nold\n<!-- END DEVICE TABLE -->"
        output = generate_support.render_document(
            text, self.registry("in_progress"), "fr")
        self.assertIn("TEST (prises)", output)
        self.assertIn("En cours d'intégration", output)

    def test_rejects_unknown_status(self):
        with self.assertRaises(ValueError):
            generate_support.render_document(
                "<!-- BEGIN DEVICE TABLE -->\n<!-- END DEVICE TABLE -->",
                self.registry("bogus"), "en")


if __name__ == "__main__":
    unittest.main()
