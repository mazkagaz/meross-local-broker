"""Deployment contracts for the broker P2 hardening."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BROKER = ROOT / "meross_local_broker/rootfs/opt/custom_broker"
sys.path.insert(0, str(BROKER))

import mqtt_tls  # noqa: E402


def test_auxiliary_mqtt_tls_verifies_hostnames():
    context = mqtt_tls.build_context()
    assert context.check_hostname is True


def test_signature_freshness_is_bounded():
    from decorator import MAX_SIGNATURE_AGE_MS
    assert MAX_SIGNATURE_AGE_MS <= 15 * 60 * 1000


def test_service_logs_are_redacted_unless_explicitly_raw():
    source = (BROKER / "blueprints/admin.py").read_text(encoding="utf-8")
    assert "?redacted=0" in source
    assert "redact_text(line)" in source
