# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
"""Tests for the paho-mqtt 2.x callback signatures used by the Meross bridge."""
import unittest
from types import SimpleNamespace
from unittest import mock

from paho.mqtt.client import convert_disconnect_error_code_to_reason_code
from paho.mqtt.enums import MQTTErrorCode
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.reasoncodes import ReasonCode

import broker_bridge

DEVICE_UUID = "aabbccddeeff00112233445566778899"


class FakeClient:
    instances = []

    def __init__(self, callback_api_version=None, client_id=None,
                 clean_session=None, protocol=None, transport=None):
        self.callback_api_version = callback_api_version
        self.client_id = client_id
        self.subscribed = []
        self.unsubscribed = []
        self.connected = None
        self.started = False
        self.stopped = False
        self.on_connect = None
        self.on_disconnect = None
        self.on_message = None
        self.on_subscribe = None
        self.on_unsubscribe = None
        FakeClient.instances.append(self)

    def username_pw_set(self, username=None, password=None):
        self.username = username
        self.password = password

    def tls_set_context(self, context):
        self.context = context

    def subscribe(self, topic=None, qos=0):
        self.subscribed.append((topic, qos))

    def unsubscribe(self, topic=None):
        self.unsubscribed.append(topic)

    def connect(self, host=None, port=None):
        self.connected = (host, port)

    def loop_start(self):
        self.started = True

    def loop_stop(self):
        self.stopped = True

    def publish(self, topic=None, payload=None):
        self.published = (topic, payload)


class FakeDb:
    def __init__(self):
        self.statuses = []

    def update_device_bridge_status(self, device_uuid=None, status=None):
        self.statuses.append((device_uuid, status))


def make_bridge():
    with mock.patch.object(broker_bridge.mqtt, "Client", FakeClient), \
            mock.patch.object(broker_bridge.ssl, "create_default_context"):
        return broker_bridge.BrokerDeviceBridge(
            broker=SimpleNamespace(),
            device_uuid=DEVICE_UUID,
            device_client_id="bridge-client",
            meross_device_mac="aa:bb:cc:dd:ee:ff",
            meross_user_id="1",
            meross_key="secret",
        )


class BridgeCallbackTest(unittest.TestCase):
    def setUp(self):
        FakeClient.instances = []
        self.db = FakeDb()
        patcher = mock.patch.object(broker_bridge, "dbhelper", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.bridge = make_bridge()

    def test_client_uses_callback_api_v2(self):
        import paho.mqtt.client as mqtt
        client = FakeClient.instances[0]
        self.assertEqual(client.callback_api_version,
                         mqtt.CallbackAPIVersion.VERSION2)

    def test_connect_success_subscribes(self):
        accepted = ReasonCode(PacketTypes.CONNACK, identifier=0)
        client = FakeClient.instances[0]
        self.bridge._on_connect(client, None, None, accepted, None)
        self.assertTrue(self.bridge._connected)
        self.assertEqual(client.subscribed,
                         [(f"/appliance/{DEVICE_UUID}/subscribe", 0)])

    def test_refused_connection_does_not_subscribe(self):
        refused = ReasonCode(PacketTypes.CONNACK, identifier=135)
        client = FakeClient.instances[0]
        self.bridge._on_connect(client, None, None, refused, None)
        self.assertFalse(self.bridge._connected)
        self.assertEqual(client.subscribed, [])

    def test_subscribe_marks_bridge_connected(self):
        client = FakeClient.instances[0]
        self.bridge._on_subscribe(client, None, 1, [0], None)
        self.assertEqual(self.db.statuses,
                         [(DEVICE_UUID, broker_bridge.BridgeStatus.CONNECTED)])

    def test_disconnect_success_does_not_count_an_error(self):
        reason = convert_disconnect_error_code_to_reason_code(
            MQTTErrorCode.MQTT_ERR_SUCCESS)
        self.bridge._connected = True
        self.bridge._on_disconnect(None, None, None, reason, None)
        self.assertFalse(self.bridge._connected)
        self.assertEqual(self.bridge._errors_count, 0)
        self.assertEqual(
            self.db.statuses,
            [(DEVICE_UUID, broker_bridge.BridgeStatus.DISCONNECTED)])

    def test_disconnect_failure_counts_an_error(self):
        reason = convert_disconnect_error_code_to_reason_code(
            MQTTErrorCode.MQTT_ERR_CONN_LOST)
        self.bridge._on_disconnect(None, None, None, reason, None)
        self.assertEqual(self.bridge._errors_count, 1)
        self.assertEqual(
            self.db.statuses,
            [(DEVICE_UUID, broker_bridge.BridgeStatus.DISCONNECTED),
             (DEVICE_UUID, broker_bridge.BridgeStatus.ERROR)])

    def test_start_connects_and_starts_the_loop(self):
        client = FakeClient.instances[0]
        self.bridge.start()
        self.assertEqual(client.connected, ("mqtt.meross.com", 2001))
        self.assertTrue(client.started)

    def test_stop_uses_the_paho_two_api(self):
        client = FakeClient.instances[0]
        self.bridge.stop()
        self.assertEqual(client.unsubscribed,
                         [f"/appliance/{DEVICE_UUID}/subscribe"])
        self.assertTrue(client.stopped)


if __name__ == "__main__":
    unittest.main()
