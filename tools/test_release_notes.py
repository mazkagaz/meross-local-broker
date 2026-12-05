#!/usr/bin/env python3
"""Unit tests for the GitHub Release notes builder."""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_notes  # noqa: E402

CHANGELOG = """# Changelog

## 1.10.2 — Local Agent TLS serialization fix

### Reliability

- one fix.

## 1.10.1 — complete log downloads

### Diagnostics

- an older entry.
"""


class ReleaseNotesTest(unittest.TestCase):
    def test_extracts_the_requested_section(self):
        title, body = release_notes.release_notes(CHANGELOG, "1.10.2")
        self.assertEqual(title, "Local Agent TLS serialization fix")
        self.assertIn("- one fix.", body)
        self.assertNotIn("older entry", body)

    def test_rejects_a_missing_section(self):
        with self.assertRaises(ValueError):
            release_notes.release_notes(CHANGELOG, "9.9.9")

    def test_rejects_an_empty_section(self):
        with self.assertRaises(ValueError):
            release_notes.release_notes(
                "## 1.10.2 — empty\n\n## 1.10.1 — old\n\n- body\n", "1.10.2")

    def test_rejects_an_invalid_tag(self):
        with self.assertRaises(ValueError):
            release_notes.tag_version("1.10.2")
        with self.assertRaises(ValueError):
            release_notes.tag_version("v1.10.2-beta.1")

    def test_rejects_a_tag_version_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            changelog = root / "CHANGELOG.md"
            config = root / "config.yaml"
            changelog.write_text(CHANGELOG, encoding="utf-8")
            config.write_text('version: "1.10.2"\n', encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    release_notes.main([
                        "--tag", "v1.10.2",
                        "--changelog", str(changelog),
                        "--config", str(config),
                        "--title",
                    ]), 0)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    release_notes.main([
                        "--tag", "v1.10.3",
                        "--changelog", str(changelog),
                        "--config", str(config),
                    ]), 1)

    def test_writes_the_release_body(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            changelog = root / "CHANGELOG.md"
            config = root / "config.yaml"
            output = root / "release.md"
            changelog.write_text(CHANGELOG, encoding="utf-8")
            config.write_text('version: "1.10.2"\n', encoding="utf-8")
            self.assertEqual(
                release_notes.main([
                    "--tag", "v1.10.2",
                    "--changelog", str(changelog),
                    "--config", str(config),
                    "--output", str(output),
                ]), 0)
            text = output.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("## 1.10.2 — "))
            self.assertIn("- one fix.", text)

    def test_current_repository_release_notes_exist(self):
        version = release_notes.configured_version(
            Path(release_notes.ROOT) /
            "meross_local_broker" / "config.yaml")
        title, body = release_notes.release_notes(
            (Path(release_notes.ROOT) /
             "meross_local_broker" / "CHANGELOG.md").read_text(
                 encoding="utf-8"), version)
        self.assertTrue(title)
        self.assertTrue(body)


if __name__ == "__main__":
    unittest.main()
