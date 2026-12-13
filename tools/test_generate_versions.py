#!/usr/bin/env python3
"""Unit tests for the README version-table generator."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_versions  # noqa: E402

REGISTRY = {
    "schema_version": 1,
    "components": {
        "broker": {
            "labels": {"en": "Broker", "fr": "Broker"},
            "version": {
                "repository": "broker",
                "path": "meross_local_broker/config.yaml",
                "format": "yaml",
                "key": "version",
            },
            "notes": {"en": "Broker note", "fr": "Note broker"},
        },
        "cloud": {
            "labels": {"en": "Cloud", "fr": "Cloud"},
            "version": {
                "repository": "cloud",
                "path": "manifest.json",
                "format": "json",
                "key": "version",
            },
            "notes": {"en": "Cloud note", "fr": "Note cloud"},
        },
        "pairer": {
            "labels": {"en": "Pairer", "fr": "Pairer"},
            "version": {
                "repository": "pairer",
                "path": "app/build.gradle",
                "format": "gradle",
                "key": "versionName",
            },
            "notes": {"en": "Pairer note", "fr": "Note pairer"},
        },
    },
    "documents": {
        "broker_en": {
            "repository": "broker",
            "path": "README.md",
            "language": "en",
            "rows": ["broker", "cloud", "pairer"],
        },
        "broker_fr": {
            "repository": "broker",
            "path": "README.fr.md",
            "language": "fr",
            "rows": ["broker", "cloud", "pairer"],
        },
    },
}

DOC = """# README

## Version compatibility

<!-- BEGIN VERSION TABLE -->
old
<!-- END VERSION TABLE -->

After.
"""
DOC_FR = DOC.replace("Version compatibility", "Compatibilité des versions")


class GenerateVersionsTest(unittest.TestCase):
    def test_renders_both_languages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            registry = self._registry(root)
            versions = generate_versions.load_versions(
                registry, root / "broker", root / "cloud", root / "pairer")
            rendered = generate_versions.render_document(
                DOC, registry, versions, registry["documents"]["broker_en"])
            self.assertIn("| Component", rendered)
            self.assertIn("| Broker", rendered)
            self.assertIn("Broker note", rendered)
            self.assertNotIn("old", rendered)
            rendered_fr = generate_versions.render_document(
                DOC_FR, registry, versions,
                registry["documents"]["broker_fr"])
            self.assertIn("| Brique", rendered_fr)
            self.assertIn("Note broker", rendered_fr)

    def test_write_then_check_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            args = self._args(root)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(generate_versions.main(args + ["--write"]), 0)
                self.assertEqual(generate_versions.main(args), 0)
            self.assertEqual(
                (root / "broker" / "README.md").read_text(
                    encoding="utf-8").count("BEGIN VERSION TABLE"), 1)

    def test_check_detects_a_version_change(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            args = self._args(root)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(generate_versions.main(args + ["--write"]), 0)
            config = root / "broker" / "meross_local_broker" / "config.yaml"
            config.write_text('version: "9.9.9"\n', encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_versions.main(args), 1)

    def test_rejects_missing_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            (root / "broker" / "README.md").write_text(
                "# no table\n", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_versions.main(self._args(root)), 1)

    def test_rejects_unknown_component(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["documents"]["broker_en"]["rows"].append("unknown")
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            self._write_registry(root, registry)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_versions.main(self._args(root)), 1)

    def test_rejects_missing_version_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            (root / "cloud" / "manifest.json").unlink()
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_versions.main(self._args(root)), 1)

    def test_rejects_a_literal_version(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["components"]["broker"]["version"] = "1.10.2"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_versions.load_registry(path)

    def test_rejects_unknown_component_keys(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["components"]["broker"]["value"] = "1.10.2"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_versions.load_registry(path)

    def test_rejects_unknown_version_keys(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["components"]["broker"]["version"]["value"] = "1.10.2"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_versions.load_registry(path)

    def test_rejects_unknown_document_keys(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["documents"]["broker_en"]["template"] = "x"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_versions.load_registry(path)

    def test_rejects_duplicate_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            (root / "broker" / "README.md").write_text(
                DOC + "\n<!-- BEGIN VERSION TABLE -->\n<!-- END VERSION TABLE -->\n",
                encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate_versions.main(self._args(root)), 1)

    def _fixture(self, root: Path):
        broker = root / "broker"
        cloud = root / "cloud"
        pairer = root / "pairer"
        (broker / "meross_local_broker").mkdir(parents=True)
        (broker / "meross_local_broker" / "config.yaml").write_text(
            'version: "1.10.2"\n', encoding="utf-8")
        (broker / "README.md").write_text(DOC, encoding="utf-8")
        (broker / "README.fr.md").write_text(DOC_FR, encoding="utf-8")
        cloud.mkdir()
        (cloud / "manifest.json").write_text(
            json.dumps({"version": "4.1.1"}), encoding="utf-8")
        (pairer / "app").mkdir(parents=True)
        (pairer / "app" / "build.gradle").write_text(
            'android { defaultConfig { versionName "2.5.1" } }\n',
            encoding="utf-8")
        self._write_registry(root, REGISTRY)
        return root

    def _write_registry(self, root: Path, registry):
        (root / "registry.json").write_text(
            json.dumps(registry), encoding="utf-8")

    def _registry(self, root: Path):
        return generate_versions.load_registry(root / "registry.json")

    def _args(self, root: Path):
        return [
            "--registry", str(root / "registry.json"),
            "--broker-root", str(root / "broker"),
            "--cloud-root", str(root / "cloud"),
            "--pairer-root", str(root / "pairer"),
        ]


if __name__ == "__main__":
    unittest.main()

    def test_structured_notes_keep_only_three_recent_entries(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["components"]["broker"]["notes"] = {
            "en": {
                "minimum": "Minimum 1.0.0.",
                "recent": [f"**2.{index}.0** change {index}." for index in range(1, 6)],
                "changelog": "https://example.test/CHANGELOG.md",
            },
            "fr": {
                "minimum": "Minimum 1.0.0.",
                "recent": [f"**2.{index}.0** changement {index}." for index in range(1, 6)],
                "changelog": "https://example.test/CHANGELOG.md",
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            self._write_registry(root, registry)
            registry = self._registry(root)
            versions = generate_versions.load_versions(
                registry, root / "broker", root / "cloud", root / "pairer")
            rendered = generate_versions.render_document(
                DOC, registry, versions, registry["documents"]["broker_en"])
            self.assertIn("Minimum 1.0.0.", rendered)
            self.assertIn("2.1.0", rendered)
            self.assertIn("2.3.0", rendered)
            self.assertNotIn("2.4.0", rendered)
            self.assertNotIn("2.5.0", rendered)
            self.assertIn("[Changelog](https://example.test/CHANGELOG.md)", rendered)

    def test_rejects_incomplete_structured_notes(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["components"]["broker"]["notes"] = {
            "en": {"minimum": "Minimum 1.0.0.", "recent": []},
            "fr": {"minimum": "Minimum 1.0.0.", "recent": []},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_versions.load_registry(path)
