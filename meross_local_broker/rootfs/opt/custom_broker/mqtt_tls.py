"""Shared TLS policy for auxiliary MQTT clients."""
from __future__ import annotations

import ssl
from typing import Optional


def build_context(ca_file: Optional[str] = None) -> ssl.SSLContext:
    """Return a context that verifies both the chain and the broker host."""
    context = ssl.create_default_context(cafile=ca_file)
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context
