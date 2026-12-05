"""Unit tests for the persistent Local Agent secret and auth files."""
from __future__ import annotations

import base64
import hashlib
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent_secret import (
    AgentSecretError,
    _mosquitto_owner,
    ensure_auth,
    ensure_secret,
    hash_password,
    load_secret,
    rotate_auth,
    write_auth_files,
)


class AgentSecretTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.secret = self.root / "agent.secret"
        self.auth_pw = self.root / "auth.pw"
        self.auth_acl = self.root / "auth.acl"

    def test_creates_secret_with_owner_only_permissions(self):
        secret, created = ensure_secret(str(self.secret))
        self.assertTrue(created)
        self.assertEqual(stat.S_IMODE(self.secret.stat().st_mode), 0o600)
        self.assertEqual(load_secret(str(self.secret)), secret)
        self.assertEqual(len(base64.b64decode(secret)), 32)

    def test_reuses_existing_secret(self):
        first, created = ensure_secret(str(self.secret))
        self.assertTrue(created)
        second, created = ensure_secret(str(self.secret))
        self.assertFalse(created)
        self.assertEqual(first, second)

    def test_invalid_secret_is_repaired(self):
        self.secret.write_text("not-base64", encoding="utf-8")
        secret, created = ensure_secret(str(self.secret))
        self.assertTrue(created)
        self.assertNotEqual(secret, "not-base64")

    def test_missing_secret_raises_on_pure_load(self):
        with self.assertRaises(AgentSecretError):
            load_secret(str(self.secret))

    def test_unreadable_secret_is_not_overwritten(self):
        self.secret.write_text("keep-me", encoding="utf-8")
        with patch("builtins.open", side_effect=PermissionError("denied")), \
                self.assertRaises(AgentSecretError):
            ensure_secret(str(self.secret))
        self.assertEqual(self.secret.read_text(encoding="utf-8"), "keep-me")

    def test_hash_matches_go_auth_pbkdf2_format(self):
        hashed = hash_password("secret")
        algorithm, digest_name, iterations, salt_b64, value_b64 = hashed.split("$")
        self.assertEqual(algorithm, "PBKDF2")
        self.assertEqual(digest_name, "sha512")
        self.assertEqual(int(iterations), 100_000)
        salt = base64.b64decode(salt_b64)
        expected = hashlib.pbkdf2_hmac(
            "sha512", b"secret", salt, 100_000, dklen=64)
        self.assertEqual(base64.b64decode(value_b64), expected)

    def test_non_root_writer_uses_its_uid_and_mosquitto_group(self):
        group = type("Group", (), {"gr_gid": 42})()
        with patch("agent_secret.os.geteuid", return_value=1234), \
                patch("agent_secret.os.getgroups", return_value=[42]), \
                patch("agent_secret.grp.getgrnam", return_value=group):
            self.assertEqual(_mosquitto_owner(), (1234, 42))

        with patch("agent_secret.os.geteuid", return_value=1234), \
                patch("agent_secret.os.getgroups", return_value=[7]), \
                patch("agent_secret.grp.getgrnam", return_value=group):
            self.assertIsNone(_mosquitto_owner())

    def test_auth_files_are_atomic_and_readable(self):
        secret, created = ensure_secret(str(self.secret))
        self.assertTrue(created)
        write_auth_files(secret, str(self.auth_pw), str(self.auth_acl))
        self.assertTrue(self.auth_pw.read_text().startswith("_agent:PBKDF2$"))
        self.assertEqual(
            self.auth_acl.read_text(), "user _agent\ntopic readwrite #\n")
        self.assertEqual(stat.S_IMODE(self.auth_pw.stat().st_mode), 0o640)
        self.assertEqual(stat.S_IMODE(self.auth_acl.stat().st_mode), 0o640)

    def test_ensure_auth_reports_secret_creation(self):
        changed = ensure_auth(
            str(self.secret), str(self.auth_pw), str(self.auth_acl))
        self.assertTrue(changed)
        changed = ensure_auth(
            str(self.secret), str(self.auth_pw), str(self.auth_acl))
        self.assertFalse(changed)
        self.assertTrue(self.auth_pw.exists())
        self.assertTrue(self.auth_acl.exists())

    def test_rotation_changes_the_secret_and_auth_file(self):
        first = rotate_auth(
            str(self.secret), str(self.auth_pw), str(self.auth_acl))
        first_pw = self.auth_pw.read_text()
        second = rotate_auth(
            str(self.secret), str(self.auth_pw), str(self.auth_acl))
        self.assertNotEqual(first, second)
        self.assertNotEqual(first_pw, self.auth_pw.read_text())


if __name__ == "__main__":
    unittest.main()
