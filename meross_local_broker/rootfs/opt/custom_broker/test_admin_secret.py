"""Admin secret lifecycle."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import admin_secret


class AdminSecretTest(unittest.TestCase):
    def test_secret_is_stable_and_private(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "admin.secret")
            first = admin_secret.ensure(path)
            second = admin_secret.ensure(path)
            self.assertEqual(first, second)
            self.assertGreaterEqual(len(first), 32)
            self.assertEqual(Path(path).stat().st_mode & 0o777, 0o640)

    def test_current_prefers_environment(self):
        with patch.dict(os.environ, {admin_secret.ENV_NAME: "from-env"}):
            self.assertEqual(admin_secret.current(), "from-env")

    def test_current_reads_the_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "admin.secret")
            token = admin_secret.ensure(path)
            with patch.object(admin_secret, "PATH", path), \
                    patch.dict(os.environ, {}, clear=True):
                self.assertEqual(admin_secret.current(), token)

    def test_missing_secret_is_none(self):
        with patch.object(admin_secret, "PATH", "/tmp/does-not-exist"), \
                patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(admin_secret.current())


if __name__ == "__main__":
    unittest.main()
