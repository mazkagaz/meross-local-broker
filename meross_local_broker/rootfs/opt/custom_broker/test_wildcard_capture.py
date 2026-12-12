# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
"""Unit tests for the on-demand wildcard capture subscriber."""
import json
import threading
import time
import unittest
from types import SimpleNamespace

from wildcard_capture import WILDCARD_TOPICS, WildcardCapture


class FakeCapture:
    def __init__(self, status):
        self._status = status
        self.ready = []
        self.cleared = []
        self.messages = []

    def status(self):
        return dict(self._status)

    def mark_wildcard_ready(self, session_id):
        self.ready.append(session_id)
        return True

    def clear_wildcard_ready(self, session_id):
        self.cleared.append(session_id)

    def record_message(self, topic, payload, direction=None, source="legacy"):
        self.messages.append((topic, payload, source))


class FakeClient:
    def __init__(self, client_id):
        self.client_id = client_id
        self.subscribed = None
        self.connected = None
        self.disconnected = False
        self.loop_event = threading.Event()
        self.on_connect = None
        self.on_subscribe = None
        self.on_message = None
        self.on_disconnect = None

    def username_pw_set(self, **kwargs):
        self.credentials = kwargs

    def tls_set_context(self, context):
        self.tls_context = context

    def reconnect_delay_set(self, **kwargs):
        self.reconnect_delay = kwargs

    def connect(self, host, port, keepalive=60):
        self.connected = (host, port, keepalive)

    def subscribe(self, topics):
        self.subscribed = topics

    def loop_forever(self, retry_first_connection=False):
        self.retry_first_connection = retry_first_connection
        self.loop_event.wait(2)

    def disconnect(self):
        self.disconnected = True
        self.loop_event.set()


class WildcardCaptureTest(unittest.TestCase):
    def setUp(self):
        self.session_id = "20261202T220000Z-abcdef"
        self.capture = FakeCapture({
            "active": True,
            "scope": "wildcard",
            "session_id": self.session_id,
        })
        self.clients = []

        def factory(client_id):
            client = FakeClient(client_id)
            self.clients.append(client)
            return client

        self.wildcard = WildcardCapture(
            hostname="localhost", port=2001,
            username="agent", password="secret", cert_ca=None,
            capture=self.capture, client_factory=factory,
            watch_interval=0.01)
        self.wildcard.start()
        deadline = time.monotonic() + 2
        while not self.clients and time.monotonic() < deadline:
            time.sleep(0.01)
        if not self.clients:
            self.fail("wildcard client was not created")
        self.client = self.clients[0]

    def tearDown(self):
        self.wildcard.stop()

    def test_subscribes_and_publishes_readiness(self):
        accepted = SimpleNamespace(is_failure=False)
        self.client.on_connect(
            self.client, None, None, accepted, None)
        self.assertEqual(self.client.subscribed, list(WILDCARD_TOPICS))
        self.client.on_subscribe(
            self.client, None, None, [], None)
        self.assertEqual(self.capture.ready, [self.session_id])

    def test_messages_are_recorded_as_wildcard_source(self):
        payload = {
            "header": {"namespace": "Appliance.Test", "method": "PUSH"},
            "payload": {"value": 1},
        }
        self.client.on_message(
            self.client, None,
            SimpleNamespace(topic="/custom/arbitrary",
                            payload=json.dumps(payload).encode()))
        self.assertEqual(
            self.capture.messages,
            [("/custom/arbitrary", payload, "wildcard")])

    def test_teardown_disconnects_and_clears_readiness(self):
        self.client.on_connect(
            self.client, None, None,
            SimpleNamespace(is_failure=False), None)
        self.client.on_subscribe(
            self.client, None, None, [], None)
        self.wildcard.stop()
        self.assertTrue(self.client.disconnected)
        self.assertEqual(self.capture.cleared, [self.session_id])


    def test_disconnect_failure_is_logged(self):
        def broken_disconnect():
            raise RuntimeError("boom")
        self.client.disconnect = broken_disconnect
        self.wildcard._client = self.client
        self.wildcard._session_id = self.session_id
        with self.assertLogs(level="WARNING") as logs:
            self.wildcard._stop_client()
        self.assertTrue(any("disconnect failed" in line.lower()
                            for line in logs.output))


if __name__ == "__main__":
    unittest.main()
