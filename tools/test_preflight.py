#!/usr/bin/env python3
"""Tests for the broker-contracts pin coherence checks in preflight."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight  # noqa: E402

SHA_A = "a" * 40
SHA_B = "b" * 40
INDENT = " " * 10


def _workflow_text(ref: str, *, repository: str = preflight.BROKER_REPOSITORY,
                   path: str = preflight.BROKER_PATH,
                   extra_ref: str | None = None) -> str:
    """A minimal workflow carrying one broker checkout block (real indentation)."""
    lines = [
        "jobs:",
        "  test:",
        "    steps:",
        "      - uses: actions/checkout@abc",
        "        with:",
        f"{INDENT}{repository}",
        f"{INDENT}ref: {ref}",
        f"{INDENT}{path}",
    ]
    if extra_ref is not None:
        lines += [
            "      - uses: actions/checkout@def",
            "        with:",
            f"{INDENT}repository: mazkagaz/other-repo",
            f"{INDENT}ref: {extra_ref}",
        ]
    return "\n".join(lines) + "\n"


class FindBrokerRefTest(unittest.TestCase):
    def test_nominal_returns_sha(self):
        lines = _workflow_text(SHA_A).splitlines()
        assert preflight._find_broker_ref(lines, "ci.yaml") == SHA_A

    def test_block_absent_raises(self):
        lines = "jobs:\n  test:\n    steps: []\n".splitlines()
        with self.assertRaises(SystemExit):
            preflight._find_broker_ref(lines, "ci.yaml")

    def test_block_duplicated_raises(self):
        text = _workflow_text(SHA_A) + _workflow_text(SHA_A)
        with self.assertRaises(SystemExit):
            preflight._find_broker_ref(text.splitlines(), "ci.yaml")

    def test_ref_missing_raises(self):
        lines = [
            f"{INDENT}{preflight.BROKER_REPOSITORY}",
            f"{INDENT}{preflight.BROKER_PATH}",
        ]
        with self.assertRaises(SystemExit):
            preflight._find_broker_ref(lines, "ci.yaml")

    def test_ref_wrong_format_raises(self):
        lines = _workflow_text("main").splitlines()
        with self.assertRaises(SystemExit):
            preflight._find_broker_ref(lines, "ci.yaml")

    def test_path_missing_raises(self):
        lines = [
            f"{INDENT}{preflight.BROKER_REPOSITORY}",
            f"{INDENT}ref: {SHA_A}",
            f"{INDENT}path: other-dest",
        ]
        with self.assertRaises(SystemExit):
            preflight._find_broker_ref(lines, "ci.yaml")

    def test_ambiguous_extra_ref_raises(self):
        lines = _workflow_text(SHA_A, extra_ref=SHA_B).splitlines()
        with self.assertRaises(SystemExit):
            preflight._find_broker_ref(lines, "ci.yaml")


class PinChecksTest(unittest.TestCase):
    def _cloud(self, root: Path, ci_ref: str | None, release_ref: str | None) -> None:
        workflows = root / ".github" / "workflows"
        workflows.mkdir(parents=True)
        if ci_ref is not None:
            (workflows / "ci.yaml").write_text(_workflow_text(ci_ref), encoding="utf-8")
        if release_ref is not None:
            (workflows / "release.yaml").write_text(
                _workflow_text(release_ref), encoding="utf-8")

    def test_divergent_refs_raise(self):
        with tempfile.TemporaryDirectory() as tmp, \
                tempfile.TemporaryDirectory() as fixtures:
            root = Path(tmp)
            self._cloud(root, SHA_A, SHA_B)
            with mock.patch.object(preflight, "CLOUD", root):
                with self.assertRaises(SystemExit):
                    preflight.pin_checks(Path(fixtures))

    def test_missing_workflow_raises(self):
        with tempfile.TemporaryDirectory() as tmp, \
                tempfile.TemporaryDirectory() as fixtures:
            root = Path(tmp)
            self._cloud(root, SHA_A, None)  # release.yaml absent
            with mock.patch.object(preflight, "CLOUD", root):
                with self.assertRaises(SystemExit):
                    preflight.pin_checks(Path(fixtures))

    def test_matching_refs_pass(self):
        with tempfile.TemporaryDirectory() as tmp, \
                tempfile.TemporaryDirectory() as fixtures:
            root = Path(tmp)
            self._cloud(root, SHA_A, SHA_A)
            ok = CompletedProcess([], 0, stdout=b"", stderr=b"")
            with mock.patch.object(preflight, "CLOUD", root), \
                    mock.patch.object(preflight.subprocess, "run", return_value=ok):
                # empty fixtures dir -> no staleness loop; cat-file existence mocked OK
                preflight.pin_checks(Path(fixtures))


if __name__ == "__main__":
    unittest.main()
