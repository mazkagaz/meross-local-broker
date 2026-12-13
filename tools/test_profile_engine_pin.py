#!/usr/bin/env python3
"""Tests for the shared profile-engine pin helper."""
from __future__ import annotations

import sys
import tempfile
import unittest
from subprocess import CompletedProcess
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_engine_pin as pin  # noqa: E402


class ProfileEnginePinTest(unittest.TestCase):
    def test_engine_file_requires_pin(self):
        shared = f"{pin.SHARED_PREFIX}manifest.py"
        assert pin.classify_paths([shared, "README.md"]) == [shared]

    def test_tests_only_needs_no_pin(self):
        assert pin.classify_paths([
            "tests/docker/test_profile_identity.py",
            "meross_local_broker/rootfs/opt/custom_broker/test_profiles.py",
        ]) == []

    def test_unknown_engine_file_needs_no_pin(self):
        assert pin.classify_paths([
            f"{pin.SHARED_PREFIX}not_in_the_manifest.py"]) == []

    def test_update_refs_replaces_all_four(self):
        with tempfile.TemporaryDirectory() as directory:
            files = [Path(directory) / "ci.yaml", Path(directory) / "release.yaml"]
            files[0].write_text("ref: " + "a" * 40 + "\n" * 2, encoding="utf-8")
            files[0].write_text(
                "          ref: " + "a" * 40 + "\n"
                "          ref: " + "a" * 40 + "\n"
                "          ref: " + "a" * 40 + "\n", encoding="utf-8")
            files[1].write_text(
                "          ref: " + "a" * 40 + "\n", encoding="utf-8")
            with mock.patch.object(pin, "PIN_FILES", tuple(files)):
                pin.update_refs("b" * 40)
                assert pin.read_refs() == ["b" * 40] * 4
            assert all("ref: " + "b" * 40 in path.read_text()
                       for path in files)

    def test_refs_must_be_four(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ci.yaml"
            path.write_text("ref: " + "a" * 40 + "\n", encoding="utf-8")
            with mock.patch.object(pin, "PIN_FILES", (path,)):
                with self.assertRaises(SystemExit):
                    pin.update_refs("b" * 40)

    def test_resolve_cloud_pr_returns_merge_commit(self):
        with mock.patch.object(pin.subprocess, "run") as run:
            run.return_value = CompletedProcess(
                [], 0, stdout="c" * 40 + "\n", stderr="")
            assert pin.resolve_cloud_pr(164) == "c" * 40
        assert "164" in run.call_args.args[0]

    def test_resolve_cloud_pr_rejects_unmerged(self):
        with mock.patch.object(pin.subprocess, "run") as run:
            run.return_value = CompletedProcess(
                [], 0, stdout="", stderr="")
            with self.assertRaises(SystemExit):
                pin.resolve_cloud_pr(164)

    def test_cloud_pr_requires_apply_or_verify(self):
        with self.assertRaises(SystemExit):
            pin.main(["--cloud-pr", "164"])


if __name__ == "__main__":
    unittest.main()
