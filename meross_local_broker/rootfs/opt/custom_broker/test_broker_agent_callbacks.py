# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
"""Tests for the paho-mqtt 2.x callback signatures used by the broker agent."""
import sys
import unittest
from unittest import mock

import paho.mqtt.client as mqtt
from paho.mqtt.client import convert_disconnect_error_code_to_reason_code
from paho.mqtt.enums import MQTTErrorCode
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.reasoncodes import ReasonCode

import broker_agent


def make_broker():
    return broker_agent.Broker(
        hostname="localhost", port=2001, username="u", password="p",
        cert_ca=None, enable_bridging=False, device_timezone=None)


class ConnectCallbackTest(unittest.TestCase):
    def setUp(self):
        self.broker = make_broker()
        self.accepted = ReasonCode(PacketTypes.CONNACK, identifier=0)
        # MQTT 5 "Not authorized" maps to CONNACK return code 5 in MQTT 3.1.1.
        self.refused = ReasonCode(PacketTypes.CONNACK, identifier=135)

    def test_client_uses_callback_api_v2(self):
        self.assertEqual(self.broker.c.callback_api_version,
                         mqtt.CallbackAPIVersion.VERSION2)

    def test_success_subscribes_to_the_agent_topics(self):
        with mock.patch.object(self.broker.c, "subscribe") as subscribe:
            self.broker._on_connect(None, None, None, self.accepted, None)
        subscribe.assert_called_once()
        topics = subscribe.call_args.args[0]
        self.assertEqual(topics, [
            (broker_agent.NAT_TOPIC, 2),
            (broker_agent.APPLIANCE_MESSAGE_TOPICS, 2),
            (broker_agent.DISCONNECTION_TOPIC, 2),
            (broker_agent.APPLIANCE_SUBSCRIBE_TOPIC, 2),
            (broker_agent.AGENT_TOPIC, 2),
        ])
        self.assertNotIn(("#", 0), topics)

    def test_refused_connection_does_not_subscribe(self):
        with mock.patch.object(self.broker.c, "subscribe") as subscribe:
            self.broker._on_connect(None, None, None, self.refused, None)
        subscribe.assert_not_called()


class DisconnectCallbackTest(unittest.TestCase):
    def setUp(self):
        self.broker = make_broker()

    def test_success_does_not_warn(self):
        reason = convert_disconnect_error_code_to_reason_code(
            MQTTErrorCode.MQTT_ERR_SUCCESS)
        with mock.patch.object(broker_agent.l, "warning") as warning:
            self.broker._on_disconnect(None, None, None, reason, None)
        warning.assert_not_called()

    def test_connection_loss_warns(self):
        reason = convert_disconnect_error_code_to_reason_code(
            MQTTErrorCode.MQTT_ERR_CONN_LOST)
        with mock.patch.object(broker_agent.l, "warning") as warning:
            self.broker._on_disconnect(None, None, None, reason, None)
        warning.assert_called_once()


class SetdownTest(unittest.TestCase):
    def test_setdown_uses_the_paho_two_api(self):
        broker = make_broker()
        broker.setdown()  # loop_stop() must be called without the removed force argument.


class ArgumentParsingTest(unittest.TestCase):
    def test_accepts_password_file(self):
        argv = [
            "broker_agent.py", "--username", "_agent",
            "--password-file", "/data/agent.secret",
            "--cert-ca", "/data/ca.crt",
        ]
        with mock.patch.object(sys, "argv", argv):
            args = broker_agent.parse_args()
        self.assertEqual(args.password_file, "/data/agent.secret")
        self.assertIsNone(args.password)

    def test_password_and_password_file_are_mutually_exclusive(self):
        argv = [
            "broker_agent.py", "--username", "_agent",
            "--password", "secret", "--password-file", "/data/agent.secret",
            "--cert-ca", "/data/ca.crt",
        ]
        with mock.patch.object(sys, "argv", argv), \
                self.assertRaises(SystemExit):
            broker_agent.parse_args()


if __name__ == "__main__":
    unittest.main()
