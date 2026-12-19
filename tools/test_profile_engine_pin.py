#!/usr/bin/env python3
"""Tests for the shared profile-engine pin helper."""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from subprocess import CalledProcessError, CompletedProcess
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

    def _freshness(self, *, pin_hashes=None, main_hashes=None,
                   files=None, sources=None, pin_ref="a" * 40,
                   main_ref="origin/main",
                   main_sha="b" * 40):
        all_files = set(pin.FILES) | {"__init__.py", "scheduler.py"}
        active_files = set(all_files if files is None else files)
        pin_hashes = dict(
            pin_hashes or {name: f"pin-{name}" for name in pin.FILES})
        main_hashes = dict(
            main_hashes or {name: pin_hashes.get(name, f"main-{name}")
                            for name in pin.FILES})
        sources = dict(sources or {})

        def fake_git(*args, cwd=pin.ROOT):
            command = args[0]
            if command == "ls-tree":
                return "\n".join(sorted(active_files))
            if command == "rev-parse":
                spec = args[1]
                if ":" not in spec:
                    return main_sha
                ref, relative = spec.split(":", 1)
                name = relative.rsplit("/", 1)[-1]
                hashes = pin_hashes if ref == pin_ref else main_hashes
                if name not in hashes:
                    raise CalledProcessError(1, ["git", *args])
                return hashes[name]
            if command == "show":
                ref, relative = args[1].split(":", 1)
                name = relative.rsplit("/", 1)[-1]
                if (ref, name) in sources:
                    return sources[(ref, name)]
                return sources.get(name, "import os\n")
            if command == "log":
                return "e" * 40
            raise AssertionError(args)

        output = io.StringIO()
        with mock.patch.object(pin, "read_refs", return_value=[pin_ref] * 4), \
                mock.patch.object(pin, "_git", side_effect=fake_git), \
                contextlib.redirect_stdout(output):
            code = pin.check_freshness(Path("/tmp/cloud"), pin_ref, main_ref)
        return code, output.getvalue()

    def test_freshness_nominal(self):
        code, output = self._freshness()
        assert code == 0
        assert "PIN-FRESH" in output
        assert "not self-contained" not in output

    def test_freshness_reports_derived_file(self):
        pin_hashes = {name: f"pin-{name}" for name in pin.FILES}
        main_hashes = dict(pin_hashes)
        main_hashes["compiler.py"] = "changed"
        code, output = self._freshness(
            pin_hashes=pin_hashes, main_hashes=main_hashes)
        assert code == 1
        assert "PIN-STALE" in output
        assert "compiler.py" in output
        assert "--apply --cloud-pr" in output

    def test_freshness_reports_unknown_engine_file(self):
        files = set(pin.FILES) | {"__init__.py", "scheduler.py", "new_module.py"}
        code, output = self._freshness(files=files)
        assert code == 1
        assert "PIN-STALE" in output
        assert "unknown engine file: new_module.py" in output

    def test_freshness_allows_init_wrapper(self):
        code, output = self._freshness()
        assert code == 0
        assert "PIN-FRESH" in output

    def test_freshness_allows_scheduler_dependency_exception(self):
        files = set(pin.FILES) | {"__init__.py", "scheduler.py"}
        code, output = self._freshness(files=files)
        assert code == 0
        assert "scheduler.py" not in output

    def test_freshness_reports_missing_file(self):
        files = set(pin.FILES) | {"__init__.py", "scheduler.py"}
        files.remove("toggle.py")
        code, output = self._freshness(files=files)
        assert code == 1
        assert "missing from origin/main: toggle.py" in output

    def test_freshness_ignores_docs_commit_noise(self):
        pin_hashes = {name: f"hash-{name}" for name in pin.FILES}
        code, output = self._freshness(
            pin_hashes=pin_hashes, pin_ref="a" * 40,
            main_sha="b" * 40)
        assert code == 0
        assert f"PIN-FRESH {'a' * 40} {'b' * 40}" in output

    def test_freshness_rejects_disagreeing_refs(self):
        refs = ["a" * 40, "b" * 40, "a" * 40, "a" * 40]
        with mock.patch.object(pin, "read_refs", return_value=refs), \
                mock.patch.object(pin, "check_freshness") as check:
            with self.assertRaises(SystemExit):
                pin.main(["--freshness", "--cloud", "/tmp/cloud"])
            check.assert_not_called()

    def test_freshness_rejects_parent_import(self):
        source = "from ..clock_diagnostics import parse_header_timestamp\n"
        code, output = self._freshness(
            sources={"compiler.py": source})
        assert code == 1
        assert "not self-contained" in output
        assert "compiler.py" in output

    def test_freshness_accepts_clean_imports(self):
        source = "from .models import x\nimport os\n"
        code, output = self._freshness(
            sources={"compiler.py": source})
        assert code == 0
        assert "not self-contained" not in output

    def test_freshness_ignores_parent_import_in_docstring_or_comment(self):
        source = '"""\nfrom ..fake import value\n"""\n# from ..other import x\nimport os\n'
        code, output = self._freshness(sources={"compiler.py": source})
        assert code == 0
        assert "not self-contained" not in output


if __name__ == "__main__":
    unittest.main()
