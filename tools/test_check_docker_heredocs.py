#!/usr/bin/env python3
"""Tests for the docker heredoc guard (tools/check_docker_heredocs.py)."""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_docker_heredocs as guard  # noqa: E402


def _write(root: Path, content: str) -> Path:
    script = root / "case.sh"
    script.write_text(content, encoding="utf-8")
    return script


class DockerHeredocGuardTest(unittest.TestCase):
    def test_single_line_docker_run_without_i_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "#!/usr/bin/env bash\n"
                "docker run --rm --entrypoint python3 \"$IMAGE\" - <<'PY'\n"
                "print('dormant')\n"
                "PY\n"
            ))
            violations = guard.find_violations(script)

        self.assertEqual([lineno for lineno, _ in violations], [2])

    def test_multi_line_docker_exec_without_i_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "#!/usr/bin/env bash\n"
                "docker exec \"$BROKER\" python3 - \\\n"
                "    <<'PY'\n"
                "print('dormant')\n"
                "PY\n"
            ))
            violations = guard.find_violations(script)

        self.assertEqual([lineno for lineno, _ in violations], [2])

    def test_docker_run_and_exec_with_i_are_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "docker run --rm -i --entrypoint python3 \"$IMAGE\" - <<'PY'\n"
                "print('run')\n"
                "PY\n"
                "docker exec -i \"$BROKER\" python3 - <<'PY'\n"
                "print('exec')\n"
                "PY\n"
                "docker exec -i -w /opt/custom_broker \"$BROKER\" \\\n"
                "    python3 - <<'PY'\n"
                "print('exec multi-line')\n"
                "PY\n"
            ))
            violations = guard.find_violations(script)

        self.assertEqual(violations, [])

    def test_interactive_flag_bundle_is_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "docker run --rm -it \"$IMAGE\" python3 - <<'PY'\n"
                "print('bundle')\n"
                "PY\n"
            ))
            violations = guard.find_violations(script)

        self.assertEqual(violations, [])

    def test_non_docker_heredocs_are_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "cat > \"$WORK/out.yaml\" <<'EOF'\n"
                "key: value\n"
                "EOF\n"
                "python3 - \"$WORK/input.zip\" <<'PY'\n"
                "print('host-side')\n"
                "PY\n"
                "python3 - <<'PY'\n"
                "print('host-side stdin')\n"
                "PY\n"
            ))
            violations = guard.find_violations(script)

        self.assertEqual(violations, [])

    def test_heredoc_body_is_not_scanned(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "cat > \"$WORK/out.sh\" <<'EOF'\n"
                "docker exec \"$BROKER\" python3 - <<'PY'\n"
                "EOF\n"
            ))
            violations = guard.find_violations(script)

        self.assertEqual(violations, [])

    def test_dash_heredoc_with_indented_tag(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "docker exec \"$BROKER\" python3 - <<-\'PY\'\n"
                "\tprint('dormant')\n"
                "\tPY\n"
                "docker exec -i \"$BROKER\" python3 - <<-\'PY\'\n"
                "\tprint('fine')\n"
                "\tPY\n"
            ))
            violations = guard.find_violations(script)

        self.assertEqual([lineno for lineno, _ in violations], [1])

    def test_main_returns_zero_on_clean_script(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "docker run --rm -i \"$IMAGE\" python3 - <<'PY'\n"
                "print('fine')\n"
                "PY\n"
            ))
            with contextlib.redirect_stderr(io.StringIO()):
                result = guard.main([str(script)])

        self.assertEqual(result, 0)

    def test_main_reports_file_and_line_on_violation(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "#!/usr/bin/env bash\n"
                "\n"
                "docker exec \"$BROKER\" python3 - <<'PY'\n"
                "print('dormant')\n"
                "PY\n"
            ))
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                result = guard.main([str(script)])

        self.assertEqual(result, 1)
        self.assertIn(":3: docker heredoc without -i", errors.getvalue())

    def test_herestring_alone_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "MOSQUITTO_HELP=$(docker exec \"$BROKER\" mosquitto -h 2>&1 || true)\n"
                "if ! grep -q 'mosquitto version 2.1.2' <<<\"$MOSQUITTO_HELP\"; then\n"
                "    echo \"unexpected version\" >&2\n"
                "fi\n"
                "if ! grep -q 'other' <<<'literal'; then\n"
                "    echo \"unexpected too\" >&2\n"
                "fi\n"
                "docker exec -i \"$BROKER\" python3 - <<'PY'\n"
                "print('fine')\n"
                "PY\n"
            ))
            violations = guard.find_violations(script)
            with contextlib.redirect_stderr(io.StringIO()):
                result = guard.main([str(script)])

        self.assertEqual(violations, [])
        self.assertEqual(result, 0)

    def test_herestring_does_not_hide_following_violations(self):
        # Regression: a herestring parsed as a heredoc marker made the scan
        # skip to EOF, hiding every violation located after it.
        with tempfile.TemporaryDirectory() as directory:
            script = _write(Path(directory), (
                "MOSQUITTO_HELP=$(docker exec \"$BROKER\" mosquitto -h 2>&1 || true)\n"
                "if ! grep -q 'mosquitto version 2.1.2' <<<\"$MOSQUITTO_HELP\"; then\n"
                "    echo \"unexpected version\" >&2\n"
                "fi\n"
                "docker exec \"$BROKER\" python3 - <<'PYCHECK'\n"
                "print('dormant')\n"
                "PYCHECK\n"
                "docker exec -w /opt/custom_broker \"$BROKER\" python3 - <<'PYCHECK'\n"
                "print('dormant too')\n"
                "PYCHECK\n"
            ))
            violations = guard.find_violations(script)
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                result = guard.main([str(script)])

        self.assertEqual([lineno for lineno, _ in violations], [5, 8])
        self.assertEqual(result, 1)
        self.assertEqual(
            errors.getvalue().count("docker heredoc without -i"), 2)

    def test_repository_scripts_are_clean(self):
        scripts = sorted(guard.DOCKER_TESTS.glob("*.sh"))
        self.assertTrue(scripts, "no docker test scripts found")
        for script in scripts:
            self.assertEqual(guard.find_violations(script), [], str(script))


if __name__ == "__main__":
    unittest.main()
