# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
"""Tests for device MQTT signature, freshness and replay checks."""
from hashlib import md5
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import broker_agent
import mqtt_integrity

DEVICE_UUID = "deviceuuid"
DEVICE_KEY = "device-key"


def build_message(timestamp, message_id="message-id", key=DEVICE_KEY, signature=None):
    if signature is None:
        signature = md5(f"{message_id}{key}{timestamp}".encode("utf8")).hexdigest()
    return {
        "header": {
            "messageId": message_id,
            "timestamp": timestamp,
            "sign": signature,
        }
    }


class DeviceMessageIntegrityTest(unittest.TestCase):
    def setUp(self):
        mqtt_integrity.reset_cache()

    def test_valid_signature_and_fresh_timestamp(self):
        payload = build_message(1_700_000_000)
        ok, reason = mqtt_integrity.evaluate(
            DEVICE_UUID, payload, DEVICE_KEY, now=1_700_000_000)
        self.assertTrue(ok, reason)

    def test_invalid_signature(self):
        payload = build_message(1_700_000_000, signature="0" * 32)
        ok, reason = mqtt_integrity.evaluate(
            DEVICE_UUID, payload, DEVICE_KEY, now=1_700_000_000)
        self.assertFalse(ok)
        self.assertEqual(reason, "invalid_signature")

    def test_stale_timestamp(self):
        payload = build_message(1_700_000_000)
        ok, reason = mqtt_integrity.evaluate(
            DEVICE_UUID, payload, DEVICE_KEY,
            now=1_700_000_000 + mqtt_integrity.MAX_SKEW_SECONDS + 1)
        self.assertFalse(ok)
        self.assertEqual(reason, "stale_timestamp")

    def test_replay_is_rejected_after_first_use(self):
        payload = build_message(1_700_000_000)
        self.assertTrue(mqtt_integrity.evaluate(
            DEVICE_UUID, payload, DEVICE_KEY, now=1_700_000_000)[0])
        ok, reason = mqtt_integrity.evaluate(
            DEVICE_UUID, payload, DEVICE_KEY, now=1_700_000_000)
        self.assertFalse(ok)
        self.assertEqual(reason, "replay")

    def test_millisecond_timestamp_is_accepted(self):
        timestamp_ms = 1_700_000_000_000
        payload = build_message(timestamp_ms)
        ok, reason = mqtt_integrity.evaluate(
            DEVICE_UUID, payload, DEVICE_KEY, now=1_700_000_000)
        self.assertTrue(ok, reason)

    def test_missing_signature_fields(self):
        ok, reason = mqtt_integrity.evaluate(
            DEVICE_UUID, {"header": {}}, DEVICE_KEY, now=1_700_000_000)
        self.assertFalse(ok)
        self.assertEqual(reason, "missing_signature_fields")

    def test_warning_is_rate_limited(self):
        self.assertTrue(mqtt_integrity.should_log(DEVICE_UUID, "invalid_signature"))
        self.assertFalse(mqtt_integrity.should_log(DEVICE_UUID, "invalid_signature"))


class BrokerIntegrityModeTest(unittest.TestCase):
    def setUp(self):
        mqtt_integrity.reset_cache()
        self.broker = broker_agent.Broker(
            hostname="localhost", port=2001, username="u", password="p",
            cert_ca=None, enable_bridging=False, device_timezone=None)
        self.db = SimpleNamespace(
            find_user_owner_by_device_uuid=lambda uuid: SimpleNamespace(
                mqtt_key=DEVICE_KEY))
        self.now = int(time.time())
        self.invalid = build_message(self.now, signature="0" * 32)

    def check(self, payload):
        with mock.patch.object(broker_agent, "dbhelper", self.db):
            return self.broker._check_device_message_integrity(
                DEVICE_UUID, payload)

    def test_observe_accepts_invalid_signature(self):
        with mock.patch.object(mqtt_integrity, "MODE", "observe"):
            self.assertTrue(self.check(self.invalid))

    def test_enforce_rejects_invalid_signature(self):
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertFalse(self.check(self.invalid))

    def test_enforce_accepts_valid_signature(self):
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertTrue(self.check(build_message(self.now)))
    def test_enforce_rejects_stale_timestamp(self):
        payload = build_message(
            self.now - mqtt_integrity.MAX_SKEW_SECONDS - 1)
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertFalse(self.check(payload))

    def test_enforce_rejects_replay(self):
        payload = build_message(self.now)
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertTrue(self.check(payload))
            self.assertFalse(self.check(payload))

    def test_enforce_rejects_missing_signature(self):
        payload = {"header": {"messageId": "missing-sign"}}
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertFalse(self.check(payload))

    def test_enforce_rejects_unknown_device(self):
        self.db.find_user_owner_by_device_uuid = lambda uuid: None
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertFalse(self.check(build_message(self.now)))

    def test_enforce_rejects_missing_device_key(self):
        self.db.find_user_owner_by_device_uuid = lambda uuid: SimpleNamespace(
            mqtt_key="")
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertFalse(self.check(build_message(self.now)))

    def test_enforce_accepts_millisecond_timestamp(self):
        payload = build_message(self.now * 1000)
        with mock.patch.object(mqtt_integrity, "MODE", "enforce"):
            self.assertTrue(self.check(payload))


if __name__ == "__main__":
    unittest.main()
