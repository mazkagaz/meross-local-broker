#!/usr/bin/env python3
"""Unit tests for the add-on options documentation checker."""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_options_docs  # noqa: E402

CONFIG = """options:
  advertise: true
  device_timezone: ""
  mqtt_integrity_mode: "observe"
  experimental: false
schema:
  advertise: "bool"
  device_timezone: "str?"
  mqtt_integrity_mode: "list(observe|enforce)"
  experimental: "bool"
"""

README = """# README

## Options

| Option | Default | Purpose |
| --- | --- | --- |
| `advertise` | `true` | mDNS |
| `device_timezone` | empty | timezone |
| `mqtt_integrity_mode` | `observe` | integrity |
| `experimental` | `false` | test |

## Next
"""

README_FR = """# README

## Options

| Option | Défaut | Rôle |
| --- | --- | --- |
| `advertise` | `true` | mDNS |
| `device_timezone` | vide | fuseau |
| `mqtt_integrity_mode` | `observe` | intégrité |
| `experimental` | `false` | test |

## Suite
"""

DOCS = """# Docs

## Options

- **`advertise`** (`true`): mDNS.
- **`device_timezone`** (empty): timezone.
- **`mqtt_integrity_mode`** (`observe`): integrity.
- **`experimental`** (`false`, experimental): test.

## Next
"""

DOCS_FR = """# Docs

## Options

- **`advertise`** (`true`) : mDNS.
- **`device_timezone`** (vide) : fuseau.
- **`mqtt_integrity_mode`** (`observe`) : intégrité.
- **`experimental`** (`false`, expérimental) : test.

## Suite
"""


class OptionsDocsTest(unittest.TestCase):
    def test_current_fixture_is_in_sync(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    check_options_docs.main(["--root", str(root)]), 0)

    def test_missing_option(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            text = (root / "README.md").read_text()
            (root / "README.md").write_text(
                text.replace("| `experimental` | `false` | test |\n", ""))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    check_options_docs.main(["--root", str(root)]), 1)

    def test_extra_option(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            text = (root / "meross_local_broker" / "DOCS.md").read_text()
            text = text.replace(
                "## Next", "- **`obsolete`** (`false`): old.\n\n## Next")
            (root / "meross_local_broker" / "DOCS.md").write_text(text)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    check_options_docs.main(["--root", str(root)]), 1)

    def test_wrong_default(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            text = (root / "README.fr.md").read_text()
            (root / "README.fr.md").write_text(
                text.replace("| `experimental` | `false` | test |",
                             "| `experimental` | `true` | test |"))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    check_options_docs.main(["--root", str(root)]), 1)

    def test_missing_section(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            (root / "README.md").write_text("# no options\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    check_options_docs.main(["--root", str(root)]), 1)

    def test_options_and_schema_must_match(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self._fixture(Path(directory))
            config = root / "meross_local_broker" / "config.yaml"
            config.write_text(CONFIG.replace('  experimental: "bool"\n', ""))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    check_options_docs.main(["--root", str(root)]), 2)

    def _fixture(self, root: Path) -> Path:
        (root / "meross_local_broker").mkdir()
        (root / "meross_local_broker" / "config.yaml").write_text(CONFIG)
        (root / "meross_local_broker" / "DOCS.md").write_text(DOCS)
        (root / "meross_local_broker" / "DOCS.fr.md").write_text(DOCS_FR)
        (root / "README.md").write_text(README)
        (root / "README.fr.md").write_text(README_FR)
        return root


if __name__ == "__main__":
    unittest.main()
