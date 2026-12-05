#!/usr/bin/env python3
"""Unit tests for the README compatibility-table checker."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_compat_tables  # noqa: E402

EN_TABLE = """| Component | Current version | Notes |
| --- | --- | --- |
| Meross Local Cloud | 4.1.1 | this integration |
| Meross Local Broker | 1.10.1 | minimum 1.3.0 |
| Meross Local Pairer | 2.5.1 | HTTPS only |
| Home Assistant | 2025.6 | tested |
"""
FR_TABLE = """| Brique | Version actuelle | Remarques |
| --- | --- | --- |
| Broker | 1.10.1 | remarques |
| Intégration Meross Local Cloud | 4.1.1 | intégration |
| Meross Local Pairer | 2.5.1 | HTTPS |
"""


class CheckCompatTablesTest(unittest.TestCase):
    def test_parses_english_and_french_tables(self):
        en = check_compat_tables._table_versions(
            self._write("README.md", EN_TABLE))
        fr = check_compat_tables._table_versions(
            self._write("README.fr.md", FR_TABLE))
        self.assertEqual(en["Meross Local Broker"], "1.10.1")
        self.assertEqual(en["Home Assistant"], "2025.6")
        self.assertEqual(fr["Intégration Meross Local Cloud"], "4.1.1")

    def test_reports_version_drift(self):
        path = self._write("README.md", EN_TABLE)
        errors = check_compat_tables._check_document(path, {
            "Meross Local Broker": "1.10.2",
            "Meross Local Pairer": "2.5.1",
        })
        self.assertEqual(len(errors), 1)
        self.assertIn("1.10.2", errors[0])

    def test_reports_missing_row(self):
        path = self._write("README.md", EN_TABLE)
        errors = check_compat_tables._check_document(path, {"Unknown": "1.0"})
        self.assertEqual(len(errors), 1)
        self.assertIn("missing row", errors[0])

    def test_write_updates_only_version_cells(self):
        path = self._write("README.md", EN_TABLE)
        changed = check_compat_tables.update_document(
            path, {"Meross Local Broker": "1.11.0"})
        self.assertTrue(changed)
        text = path.read_text(encoding="utf-8")
        self.assertIn("| Meross Local Broker | 1.11.0 | minimum 1.3.0 |", text)
        self.assertIn("| Meross Local Cloud | 4.1.1 | this integration |", text)
        self.assertEqual(len(text.splitlines()), len(EN_TABLE.splitlines()))

    def test_write_is_idempotent(self):
        path = self._write("README.md", EN_TABLE)
        self.assertFalse(check_compat_tables.update_document(
            path, {"Meross Local Broker": "1.10.1"}))

    def test_write_rejects_missing_row(self):
        path = self._write("README.md", EN_TABLE)
        with self.assertRaises(ValueError):
            check_compat_tables.update_document(path, {"Unknown": "1.0"})

    def test_versions_are_read_from_manifests(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            broker = root / "broker"
            cloud = root / "cloud"
            pairer = root / "pairer"
            (broker / "meross_local_broker").mkdir(parents=True)
            (broker / "meross_local_broker" / "config.yaml").write_text(
                'name: broker\nversion: "1.10.1"\n', encoding="utf-8")
            manifest = cloud / "custom_components" / "meross_local_cloud"
            manifest.mkdir(parents=True)
            (manifest / "manifest.json").write_text(
                json.dumps({"version": "4.1.1"}), encoding="utf-8")
            (cloud / "hacs.json").write_text(
                json.dumps({"homeassistant": "2025.6"}), encoding="utf-8")
            (pairer / "app").mkdir(parents=True)
            (pairer / "app" / "build.gradle").write_text(
                'android {\n    defaultConfig {\n'
                '        versionName "2.5.1"\n    }\n}\n', encoding="utf-8")
            versions = check_compat_tables._versions(broker, cloud, pairer)
            self.assertEqual(versions, {
                "broker": "1.10.1",
                "cloud": "4.1.1",
                "pairer": "2.5.1",
                "home_assistant": "2025.6",
            })

    def test_missing_table_is_an_error(self):
        path = self._write("README.md", "# no table\n")
        with self.assertRaises(ValueError):
            check_compat_tables._table_versions(path)

    def _write(self, name, text):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = directory / name
        path.write_text(text, encoding="utf-8")
        return path


if __name__ == "__main__":
    unittest.main()
