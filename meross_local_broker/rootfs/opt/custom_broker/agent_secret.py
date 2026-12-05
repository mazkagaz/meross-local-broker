"""Persistent credential and auth-file provisioning for the Local Agent.

The agent password used to be regenerated every time the Local Agent service
started. Mosquitto/go-auth caches the files backend at startup, so an
agent-only restart could leave the agent with a password Mosquitto did not
know. The secret is now created once in /data and reused; auth.pw is derived
from it with the PBKDF2 format expected by go-auth.
"""
from __future__ import annotations

import base64
import grp
import hashlib
import os
import pwd
import tempfile
from pathlib import Path
from typing import Optional, Tuple

AGENT_USERNAME = "_agent"
AGENT_SECRET_BYTES = 32
PBKDF2_SALT_BYTES = 16
PBKDF2_ITERATIONS = 100_000
PBKDF2_DKLEN = 64
DEFAULT_ACL = "user _agent\ntopic readwrite #\n"


class AgentSecretError(RuntimeError):
    """Raised when the persistent agent secret cannot be provisioned.

    ``repair`` is false for I/O errors (permissions, directory, ...): those
    must not be silently overwritten with a new secret.
    """

    def __init__(self, message: str, repair: bool = True) -> None:
        super().__init__(message)
        self.repair = repair


def _validate_secret(secret: str) -> str:
    secret = secret.strip()
    if not secret:
        raise AgentSecretError("agent secret is empty")
    try:
        decoded = base64.b64decode(secret, validate=True)
    except (ValueError, TypeError) as err:
        raise AgentSecretError("agent secret is not valid base64") from err
    if len(decoded) != AGENT_SECRET_BYTES:
        raise AgentSecretError(
            "agent secret must encode exactly %d bytes" % AGENT_SECRET_BYTES)
    return secret


def _atomic_write(path: str, data: str, mode: int,
                  owner: Optional[Tuple[int, int]] = None) -> None:
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix="." + os.path.basename(path) + ".", dir=directory)
    try:
        os.fchmod(fd, mode)
        if owner is not None:
            os.fchown(fd, owner[0], owner[1])
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def create_secret(path: str) -> str:
    """Create a new persistent secret atomically with mode 0600."""
    secret = base64.b64encode(
        os.urandom(AGENT_SECRET_BYTES)).decode("ascii")
    _atomic_write(path, secret + "\n", 0o600)
    return secret


def load_secret(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return _validate_secret(handle.read())
    except FileNotFoundError as err:
        raise AgentSecretError(
            "agent secret is missing: %s" % path) from err
    except OSError as err:
        raise AgentSecretError(
            "unable to read agent secret %s: %s" % (path, err),
            repair=False) from err


def ensure_secret(path: str) -> Tuple[str, bool]:
    """Return ``(secret, created)``; create or repair an invalid file."""
    if not os.path.exists(path):
        return create_secret(path), True
    try:
        return load_secret(path), False
    except AgentSecretError as err:
        if not err.repair:
            raise
        # Invalid content is repairable; callers realign Mosquitto when this
        # happens at runtime.
        return create_secret(path), True


def hash_password(secret: str) -> str:
    """Return a go-auth PBKDF2 hash for ``secret``."""
    salt = os.urandom(PBKDF2_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha512", secret.encode("utf-8"), salt,
        PBKDF2_ITERATIONS, dklen=PBKDF2_DKLEN)
    return "PBKDF2$sha512$%d$%s$%s" % (
        PBKDF2_ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"))


def _mosquitto_owner() -> Optional[Tuple[int, int]]:
    """Return the owner for go-auth files.

    The root bootstrap writes them as mosquitto. The non-root API may rotate
    them too; in that case keep the file owned by the caller and give it the
    mosquitto group, which the service account joins supplementarily.
    """
    try:
        group = grp.getgrnam("mosquitto")
    except KeyError:
        return None
    if os.geteuid() == 0:
        try:
            user = pwd.getpwnam("mosquitto")
        except KeyError:
            return None
        return user.pw_uid, group.gr_gid
    if group.gr_gid in os.getgroups():
        return os.geteuid(), group.gr_gid
    return None


def write_auth_files(secret: str, auth_pw_path: str, auth_acl_path: str,
                     username: str = AGENT_USERNAME,
                     acl: str = DEFAULT_ACL) -> None:
    """Write auth.pw and auth.acl atomically for go-auth."""
    _validate_secret(secret)
    owner = _mosquitto_owner()
    _atomic_write(
        auth_pw_path,
        "%s:%s\n" % (username, hash_password(secret)),
        0o640,
        owner=owner)
    _atomic_write(auth_acl_path, acl, 0o640, owner=owner)


def ensure_auth(secret_path: str, auth_pw_path: str,
                auth_acl_path: str) -> bool:
    """Ensure the secret and auth files exist; return True if the secret changed."""
    secret, created = ensure_secret(secret_path)
    write_auth_files(secret, auth_pw_path, auth_acl_path)
    return created


def rotate_auth(secret_path: str, auth_pw_path: str,
                auth_acl_path: str) -> str:
    """Create a new secret and rewrite both auth files."""
    secret = create_secret(secret_path)
    write_auth_files(secret, auth_pw_path, auth_acl_path)
    return secret
