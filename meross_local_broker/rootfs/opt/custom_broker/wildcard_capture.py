# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
"""On-demand MQTT subscriber for wildcard capture.

The routing client must keep a small set of non-overlapping subscriptions:
subscribing it to ``#`` as well would make Mosquitto deliver every matching
message twice and look like a replay to the integrity checker.  Wildcard
capture therefore gets its own short-lived client, created only while a
``wildcard`` capture session is active.
"""
from __future__ import annotations

import json
import ssl
import threading
import time
from typing import Callable, Optional

import paho.mqtt.client as mqtt

from capture import CaptureManager, get_capture_manager
from logger import get_logger

WATCH_INTERVAL_SECONDS = 0.25
WILDCARD_TOPICS = (("#", 2), ("$SYS/client-disconnections", 2))

_LOG = get_logger(__name__)


class WildcardCapture:
    """Watch capture sessions and run a wildcard subscriber while needed."""

    def __init__(self,
                 hostname: str,
                 port: int,
                 username: str,
                 password: str,
                 cert_ca: Optional[str],
                 capture: Optional[CaptureManager] = None,
                 client_factory: Optional[Callable[[str], mqtt.Client]] = None,
                 watch_interval: float = WATCH_INTERVAL_SECONDS):
        self.hostname = hostname
        self.port = port
        self.username = username
        self.password = password
        self.cert_ca = cert_ca
        self.capture = capture or get_capture_manager()
        self.client_factory = client_factory or self._make_client
        self.watch_interval = watch_interval
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._client: Optional[mqtt.Client] = None
        self._client_thread: Optional[threading.Thread] = None
        self._session_id: Optional[str] = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._watch, name="wildcard-capture", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._stop_client()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=3)

    def _watch(self) -> None:
        while not self._stop_event.is_set():
            try:
                status = self.capture.status() or {}
                active = bool(status.get("active")) and \
                    status.get("scope") == "wildcard"
                wanted = status.get("session_id") if active else None
                if wanted != self._session_id:
                    self._stop_client()
                    if isinstance(wanted, str) and wanted:
                        self._start_client(wanted)
            except Exception as ex:  # noqa: BLE001 - watcher must stay alive
                _LOG.warning("Wildcard capture watcher error: %s", ex)
            self._stop_event.wait(self.watch_interval)

    def _make_client(self, client_id: str) -> mqtt.Client:
        return mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id, clean_session=True,
            protocol=mqtt.MQTTv311, transport="tcp")

    def _start_client(self, session_id: str) -> None:
        try:
            suffix = session_id[-8:]
            client = self.client_factory(f"capture-{suffix}")
            client.username_pw_set(username=self.username, password=self.password)
            if self.cert_ca:
                context = ssl.create_default_context(cafile=self.cert_ca)
                context.check_hostname = False
                context.verify_mode = ssl.CERT_REQUIRED
                client.tls_set_context(context)
            client.on_connect = self._on_connect
            client.on_subscribe = self._on_subscribe
            client.on_message = self._on_message
            client.on_disconnect = self._on_disconnect
            client.reconnect_delay_set(min_delay=1, max_delay=10)
            self._client = client
            self._session_id = session_id
            self._client_thread = threading.Thread(
                target=self._run_client, args=(client, session_id),
                name="wildcard-capture-mqtt", daemon=True)
            self._client_thread.start()
            _LOG.info("Starting wildcard capture subscriber for %s", session_id)
        except Exception as ex:  # noqa: BLE001 - capture is best effort
            _LOG.warning("Unable to start wildcard capture subscriber: %s", ex)
            self._stop_client()

    def _run_client(self, client: mqtt.Client, session_id: str) -> None:
        while not self._stop_event.is_set() and \
                self._session_id == session_id:
            try:
                client.connect(self.hostname, self.port, keepalive=60)
                client.loop_forever(retry_first_connection=True)
            except Exception as ex:  # noqa: BLE001 - retry while session lives
                if not self._stop_event.is_set() and \
                        self._session_id == session_id:
                    _LOG.warning("Wildcard capture MQTT error: %s", ex)
                    time.sleep(1)
            if self._stop_event.is_set() or self._session_id != session_id:
                break

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            _LOG.warning("Wildcard capture connection refused: %s", reason_code)
            return
        client.subscribe(list(WILDCARD_TOPICS))

    def _on_subscribe(self, client, userdata, mid, reason_codes, properties):
        if client is not self._client or not self._session_id:
            return
        failed = any(
            bool(getattr(code, "is_failure", False))
            for code in (reason_codes or ()))
        if failed:
            _LOG.warning("Wildcard capture subscription failed: %s", reason_codes)
            return
        if self.capture.mark_wildcard_ready(self._session_id):
            _LOG.info("Wildcard capture subscriber ready for %s",
                      self._session_id)
        else:
            _LOG.warning("Wildcard capture session disappeared before ready")

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload)
        except (TypeError, ValueError):
            return
        if isinstance(payload, dict):
            self.capture.record_message(
                msg.topic, payload, source="wildcard")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        if not self._stop_event.is_set():
            _LOG.warning("Wildcard capture subscriber disconnected: %s",
                         reason_code)

    def _stop_client(self) -> None:
        client = self._client
        session_id = self._session_id
        thread = self._client_thread
        self._client = None
        self._session_id = None
        self._client_thread = None
        if session_id:
            self.capture.clear_wildcard_ready(session_id)
        if client is not None:
            try:
                client.disconnect()
            except Exception:  # noqa: BLE001 - best effort
                pass
        if thread is not None and thread.is_alive():
            thread.join(timeout=3)
