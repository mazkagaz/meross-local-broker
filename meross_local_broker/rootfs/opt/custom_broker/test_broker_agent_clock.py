"""Tests for the broker response to Appliance.System.Clock PUSH."""
import hashlib
import json
import time
import unittest
from types import SimpleNamespace

import broker_agent

DEVICE_UUID = "mss110test00000000000000000000h2"
DEVICE_KEY = "0123456789abcdef0123456789abcdef"


class FakeMqttClient:
    def __init__(self):
        self.published = []

    def publish(self, topic, payload):
        self.published.append((topic, json.loads(payload)))


def make_broker():
    broker = broker_agent.Broker(
        hostname="localhost", port=2001, username="u", password="p",
        cert_ca=None, enable_bridging=False, device_timezone=None)
    broker.c = FakeMqttClient()
    return broker


def make_user():
    return SimpleNamespace(user_id=1, mqtt_key=DEVICE_KEY)


def clock_payload(timestamp):
    return {
        "header": {
            "namespace": "Appliance.System.Clock",
            "method": "PUSH",
            "messageId": "clock-message-id",
            "triggerSrc": "DevBoot",
            "from": f"/appliance/{DEVICE_UUID}/publish",
            "sign": "incoming-signature",
        },
        "payload": {"clock": {"timestamp": timestamp}},
    }


def clock_messages(broker):
    return [
        (topic, message) for topic, message in broker.c.published
        if message["header"]["namespace"] == "Appliance.System.Clock"
    ]


class ClockPushReplyTest(unittest.TestCase):
    def test_replies_to_boot_relative_timestamp(self):
        broker = make_broker()

        self.assertTrue(broker._reply_to_clock_push(
            DEVICE_UUID, clock_payload(5), make_user()))

        topic, message = clock_messages(broker)[0]
        self.assertEqual(topic, f"/appliance/{DEVICE_UUID}/subscribe")
        self.assertEqual(message["header"]["method"], "PUSH")
        self.assertEqual(message["header"]["namespace"],
                         "Appliance.System.Clock")
        self.assertEqual(message["header"]["from"],
                         f"/appliance/{DEVICE_UUID}/publish")
        self.assertEqual(message["header"]["messageId"], "clock-message-id")
        self.assertEqual(message["header"]["triggerSrc"], "CloudControl")
        self.assertEqual(message["header"]["sign"], "incoming-signature")
        self.assertAlmostEqual(
            message["payload"]["clock"]["timestamp"], time.time(), delta=5)

    def test_skips_a_current_timestamp(self):
        broker = make_broker()

        self.assertFalse(broker._reply_to_clock_push(
            DEVICE_UUID, clock_payload(int(time.time())), make_user()))
        self.assertEqual(clock_messages(broker), [])

    def test_skips_an_invalid_timestamp(self):
        broker = make_broker()

        self.assertFalse(broker._reply_to_clock_push(
            DEVICE_UUID, clock_payload("not-a-number"), make_user()))
        self.assertEqual(clock_messages(broker), [])


class SessionSequenceTest(unittest.TestCase):
    def test_bind_ack_reuses_message_id_and_uses_cloud_control(self):
        broker = make_broker()
        payload = {
            "header": {
                "namespace": "Appliance.Control.Bind",
                "method": "SET",
                "messageId": "bind-message-id",
                "triggerSrc": "DevBoot",
                "from": f"/appliance/{DEVICE_UUID}/subscribe",
            },
            "payload": {"bind": {"bindTime": 1}},
        }

        self.assertTrue(broker._reply_to_bind(DEVICE_UUID, payload, make_user()))

        topic, message = broker.c.published[0]
        self.assertEqual(topic, f"/appliance/{DEVICE_UUID}/subscribe")
        header = message["header"]
        self.assertEqual(header["namespace"], "Appliance.Control.Bind")
        self.assertEqual(header["method"], "SETACK")
        self.assertEqual(header["messageId"], "bind-message-id")
        self.assertEqual(header["triggerSrc"], "CloudControl")
        self.assertEqual(header["from"], f"/appliance/{DEVICE_UUID}/publish")
        self.assertEqual(message["payload"], {})
        expected = hashlib.md5(
            f"{header['messageId']}{DEVICE_KEY}{header['timestamp']}".encode()
        ).hexdigest()
        self.assertEqual(header["sign"], expected)

    def test_consumption_config_reply_copies_header_and_payload(self):
        broker = make_broker()
        payload = {
            "header": {
                "namespace": "Appliance.Control.ConsumptionConfig",
                "method": "PUSH",
                "messageId": "config-message-id",
                "triggerSrc": "DevBoot",
                "from": f"/appliance/{DEVICE_UUID}/publish",
                "sign": "incoming-signature",
            },
            "payload": {"config": {"voltageRatio": 188}},
        }

        self.assertTrue(broker._reply_to_consumption_config(DEVICE_UUID, payload))

        topic, message = broker.c.published[0]
        self.assertEqual(topic, f"/appliance/{DEVICE_UUID}/subscribe")
        self.assertEqual(message["header"]["messageId"], "config-message-id")
        self.assertEqual(message["header"]["triggerSrc"], "CloudControl")
        self.assertEqual(message["header"]["sign"], "incoming-signature")
        self.assertEqual(message["payload"], payload["payload"])

    def test_consumption_config_requires_a_push(self):
        broker = make_broker()
        payload = {
            "header": {"namespace": "Appliance.Control.ConsumptionConfig",
                       "method": "GET"},
            "payload": {},
        }
        self.assertFalse(broker._reply_to_consumption_config(DEVICE_UUID, payload))
        self.assertEqual(broker.c.published, [])


if __name__ == "__main__":
    unittest.main()
