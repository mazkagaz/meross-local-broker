"""Per-installation secret for the ingress-only admin API."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

PATH = "/data/admin.secret"
ENV_NAME = "ADMIN_AUTH_SECRET"


def ensure(path: str = PATH) -> str:
    secret_path = Path(path)
    if secret_path.exists():
        token = secret_path.read_text(encoding="utf-8").strip()
        if token:
            return token
    token = secrets.token_urlsafe(32)
    secret_path.write_text(token + "\n", encoding="utf-8")
    os.chmod(secret_path, 0o640)
    return token


def current() -> str | None:
    token = os.environ.get(ENV_NAME)
    if token:
        return token
    try:
        token = Path(PATH).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return token or None
