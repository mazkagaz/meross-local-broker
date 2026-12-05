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


class StartTest(unittest.TestCase):
    def test_start_connects_then_starts_the_paho_network_thread(self):
        broker = make_broker()
        thread = mock.Mock()

        def loop_start():
            broker.c._thread = thread
            return mqtt.MQTT_ERR_SUCCESS

        with mock.patch.object(broker, "setup") as setup, \
                mock.patch.object(
                    broker.c, "loop_start",
                    side_effect=loop_start) as start_loop:
            broker.start()

        setup.assert_called_once_with(max_wait=60)
        start_loop.assert_called_once_with()
        self.assertIs(broker._network_thread, thread)

    def test_start_rejects_a_network_loop_that_cannot_start(self):
        broker = make_broker()
        with mock.patch.object(broker, "setup"), \
                mock.patch.object(
                    broker.c, "loop_start",
                    return_value=mqtt.MQTT_ERR_INVAL):
            with self.assertRaises(RuntimeError) as raised:
                broker.start()

        self.assertIn("MQTT network loop", str(raised.exception))

    def test_start_propagates_a_setup_failure_without_starting_the_loop(self):
        broker = make_broker()
        with mock.patch.object(
                broker, "setup", side_effect=ConnectionRefusedError(111)), \
                mock.patch.object(broker.c, "loop_start") as loop_start:
            with self.assertRaises(ConnectionRefusedError):
                broker.start()

        loop_start.assert_not_called()

    def test_network_loop_alive_tracks_the_paho_thread(self):
        broker = make_broker()
        self.assertFalse(broker.network_loop_alive())

        thread = mock.Mock()
        thread.is_alive.return_value = True
        broker._network_thread = thread
        self.assertTrue(broker.network_loop_alive())

        thread.is_alive.return_value = False
        self.assertFalse(broker.network_loop_alive())


class SetdownTest(unittest.TestCase):
    def test_setdown_stops_the_network_loop_and_capture(self):
        broker = make_broker()
        broker._network_thread = mock.Mock()
        with mock.patch.object(broker.c, "disconnect") as disconnect, \
                mock.patch.object(broker.c, "loop_stop") as loop_stop, \
                mock.patch.object(
                    broker._wildcard_capture, "stop") as capture_stop:
            broker.setdown()

        disconnect.assert_called_once_with()
        loop_stop.assert_called_once_with()
        capture_stop.assert_called_once_with()
        self.assertIsNone(broker._network_thread)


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
