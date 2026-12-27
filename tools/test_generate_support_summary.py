#!/usr/bin/env python3
"""Unit tests for the supported-device summary generator."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_support_summary  # noqa: E402

REGISTRY = {
    "schema_version": 1,
    "devices": [
        {"model": "MRS100", "family_en": "MRS100 (roller shutters)",
         "family_fr": "MRS100 (volets)", "profile": True,
         "status": "validated", "reference": True},
        {"model": "MSS110", "family_en": "MSS110 (plugs)",
         "family_fr": "MSS110 (prises)", "profile": True,
         "status": "validated"},
        {"model": "MSS310", "family_en": "MSS310 (plugs)",
         "family_fr": "MSS310 (prises)", "profile": True,
         "status": "in_progress"},
        {"model": "MSG100", "family_en": "MSG100 (garage doors)",
         "family_fr": "MSG100 (portes de garage)", "profile": True,
         "status": "reported"},
    ],
}
DOC = """# README

<!-- BEGIN SUPPORT SUMMARY -->
old
<!-- END SUPPORT SUMMARY -->

## Next
"""
DOC_FR = """# README

<!-- BEGIN SUPPORT SUMMARY -->
old
<!-- END SUPPORT SUMMARY -->

## Suite
"""


class SupportSummaryTest(unittest.TestCase):
    def test_summary_lists_statuses_and_profile_count(self):
        text = generate_support_summary.summary(REGISTRY["devices"], 21, "en")
        self.assertIn("| Family", text)
        self.assertIn("MRS100 (roller shutters)", text)
        self.assertIn("Reference — validated", text)
        self.assertIn("MSS310 (plugs)", text)
        self.assertIn("In progress", text)
        self.assertIn("Reported working", text)
        self.assertIn("21 shipped profiles", text)

    def test_write_then_check_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            args = self._args(root)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(generate_support_summary.main(args + ["--write"]), 0)
                self.assertEqual(generate_support_summary.main(args), 0)
            text = (root / "broker" / "README.md").read_text()
            self.assertIn("| Family", text)
            self.assertIn("Reference — validated", text)

    def test_check_detects_a_status_change(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            args = self._args(root)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(generate_support_summary.main(args + ["--write"]), 0)
            registry = json.loads(json.dumps(REGISTRY))
            registry["devices"][0]["status"] = "reported"
            (root / "registry.json").write_text(json.dumps(registry))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_support_summary.main(args), 1)

    def test_rejects_missing_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            (root / "broker" / "README.md").write_text("# no summary\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_support_summary.main(self._args(root)), 1)

    def test_rejects_empty_registry_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            registry = {"schema_version": 1, "devices": []}
            (root / "registry.json").write_text(json.dumps(registry))
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = generate_support_summary.main(self._args(root) + ["--write"])
            self.assertEqual(code, 1)
            self.assertIn("no devices", stderr.getvalue())
            self.assertEqual((root / "broker" / "README.md").read_text(), DOC)

    def test_rejects_missing_registry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            (root / "registry.json").unlink()
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_support_summary.main(self._args(root)), 1)

    def _fixture(self, root: Path) -> Path:
        (root / "broker").mkdir()
        (root / "broker" / "README.md").write_text(DOC)
        (root / "broker" / "README.fr.md").write_text(DOC_FR)
        (root / "registry.json").write_text(json.dumps(REGISTRY))
        return root

    def _args(self, root: Path):
        return [
            "--registry", str(root / "registry.json"),
            "--broker-root", str(root / "broker"),
            "--cloud-root", str(root / "cloud"),
            "--pairer-root", str(root / "pairer"),
            "--only", "broker",
        ]


if __name__ == "__main__":
    unittest.main()
