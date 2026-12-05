# Modified for the MRS100 fork of ha-meross-local-broker (2026-11-13).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker
# Licensed under the Apache License, Version 2.0. See NOTICE.
# Modifications copyright 2026 the MRS100 fork contributors.

import argparse
import json
import logging
import os
import re
import ssl
import time
import uuid
from threading import RLock, Thread
from typing import Dict, List, Optional

import paho.mqtt.client as mqtt
from expiringdict import ExpiringDict
from compat import OnlineStatus

from agent_secret import AgentSecretError, load_secret
from broker_bridge import BrokerDeviceBridge
from capture import get_capture_manager
from database import init_db
from db_helper import dbhelper
from logger import get_logger, set_logger_level
from model.db_models import Device
import mqtt_integrity
from clock_sync import ClockObserver, ClockPolicy
from profile_match import match_devices
from profiles import get_catalog
from protocol import _build_mqtt_message
from timezone_utils import build_time_payload, build_time_rules, needs_time_sync
from time_utils import to_epoch, utcnow
from wildcard_capture import WildcardCapture

CLIENT_ID = 'broker_agent'
APPLIANCE_MESSAGE_TOPICS = '/appliance/+/publish'
APPLIANCE_SUBSCRIBE_TOPIC = '/appliance/+/subscribe'
NAT_TOPIC = '/_nat_/#'
DISCONNECTION_TOPIC = '$SYS/client-disconnections'
AGENT_TOPIC = '/_agent'

l = get_logger(__name__)

APPLIANCE_PUBLISH_TOPIC_RE = re.compile("/appliance/([a-zA-Z0-9]+)/publish")
APPLIANCE_SUBSCRIBE_TOPIC_RE = re.compile("/appliance/([a-zA-Z0-9]+)/subscribe")
DISCONNECTION_TOPIC_RE = re.compile(r"^\$SYS/client-disconnections$")
_NAT_RE = re.compile(r"/_nat_/([a-zA-Z0-9\-]+)")
_APP_RESPONSE_TOPIC_RE = re.compile(r"^/app/(\d+)(?:-[A-Za-z0-9]+)?/subscribe$")
_ACK_METHODS = {"GETACK", "SETACK", "ERROR"}
_CLIENTID_RE = re.compile('^fmware:([a-zA-Z0-9]+)_[a-zA-Z0-9]+$')
_DEVICE_UPDATE_CACHE_INTERVAL_SECONDS = 60
# The broker matches profiles from the ability document. Ask the device for it
# when missing, then refresh it rarely; the cooldown avoids request loops when
# a firmware never answers.
_ABILITY_NAMESPACE = 'Appliance.System.Ability'
_ABILITY_REFRESH_INTERVAL_SECONDS = 24 * 3600
_ABILITY_REQUEST_COOLDOWN_SECONDS = 300
# How often the agent polls Appliance.System.All from devices with stale info (devices reconnecting after a
# broker restart publish nothing on their own, so this is what keeps their status and timezone in sync)
_DEVICE_REFRESH_INTERVAL_SECONDS = 60
# Minimum interval between two Appliance.System.Time pushes to the same device (avoids loops if a device refuses it)
_TIMEZONE_SYNC_COOLDOWN_SECONDS = 600
_CLOCK_NAMESPACE = 'Appliance.System.Clock'

# MRS100 / roller-shutter support. The official cloud persists signalOpen /
# signalClose and re-applies them to the device; the local broker emulates it.
_ROLLER_SHUTTER_CONFIG_NS = 'Appliance.RollerShutter.Config'
_ROLLER_SHUTTER_STATE_NS = 'Appliance.RollerShutter.State'
_ROLLER_SHUTTER_POSITION_NS = 'Appliance.RollerShutter.Position'
_ROLLER_SHUTTER_ADJUST_NS = 'Appliance.RollerShutter.Adjust'
_ROLLER_SHUTTER_TYPES = {'mrs100', 'mss560', 'mss570', 'mrs200'}
_COVER_CONFIG_REAPPLY_COOLDOWN_SECONDS = 300


def parse_args():
    parser = argparse.ArgumentParser(description='MQTT Broker Agent')
    parser.add_argument('--port', type=int, help='MQTT server port', default=2001)
    parser.add_argument('--host', type=str, help='MQTT server hostname', default='localhost')
    parser.add_argument('--username', type=str, required=True, help='MQTT username')
    password = parser.add_mutually_exclusive_group(required=True)
    password.add_argument('--password', type=str, help='MQTT password (legacy)')
    password.add_argument('--password-file', type=str,
                         help='File containing the MQTT password')
    parser.add_argument('--debug', dest='debug', action='store_true', help='When set, prints debug messages')
    parser.add_argument('--cert-ca', required=True, type=str, help='Path to the root CA certificate path')
    parser.add_argument('--timezone', type=str, default=None,
                        help='IANA timezone (e.g. Europe/Rome) pushed to devices that report none. Disabled when omitted.')
    parser.set_defaults(debug=False)
    parser.set_defaults(enable_bridging=False)
    return parser.parse_args()


def _owner_app_topic(user_id, topic) -> Optional[str]:
    """Return ``topic`` when it is an app response topic of ``user_id``."""
    if not isinstance(topic, str):
        return None
    match = _APP_RESPONSE_TOPIC_RE.fullmatch(topic)
    if match is None or match.group(1) != str(user_id):
        return None
    return topic


def _app_forward_topics(user_id, payload: dict,
                        response_topic: Optional[str] = None) -> List[str]:
    """Topics where a device publication must be delivered for one owner.

    Command ACKs are routed only to the app response topic recorded from the
    original request; PUSH notifications always use the user topic.
    """
    default = f"/app/{user_id}/subscribe"
    header = payload.get("header") if isinstance(payload, dict) else None
    if not isinstance(header, dict):
        return [default]
    if header.get("method") not in _ACK_METHODS:
        return [default]
    target = _owner_app_topic(user_id, response_topic)
    if target is None:
        return [default]
    return [target]


def guess_subdevice_type(subdevices_data: Dict):
    if 'mts100v3' in subdevices_data:
        return 'mts100v3'
    elif 'ms100' in subdevices_data:
        return 'ms100'
    else:
        l.warning('Could not identify subdevice type from subdevice data: %s', str(subdevices_data))
        return 'unknown'


class Broker:
    def __init__(self,
                 hostname: str,
                 port: int,
                 username: str,
                 password: str,
                 cert_ca: str,
                 enable_bridging: bool,
                 device_timezone: Optional[str] = None):
        self.hostname = hostname
        self.port = port
        self.username = username
        self.password = password
        self.cert_ca = cert_ca
        self.bridging_enabled = enable_bridging
        self.device_timezone = self._validate_timezone(device_timezone)
        self._timezone_sync_attempts = {}
        self.c = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id="broker", clean_session=True,
            protocol=mqtt.MQTTv311, transport="tcp")
        self.c.username_pw_set(username=self.username, password=self.password)

        context = ssl.create_default_context(cafile=self.cert_ca)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_REQUIRED
        self.c.tls_set_context(context)

        self.c.on_connect = self._on_connect
        self.c.on_disconnect = self._on_disconnect
        self.c.on_message = self._on_message
        self.c.on_subscribe = self._on_subscribe
        self._lock = RLock()
        self._network_thread = None
        self._devices_sys_info_timestamp = {}
        self._cover_config_reapply_ts = {}
        self._ability_request_ts = {}
        self._bridges = {}
        self._clock_observer = ClockObserver()
        self._clock_policy_cache = {}

        self._nat_table = ExpiringDict(max_age_seconds=30, max_len=50000)
        # messageId -> app response topic of the requesting client
        self._app_response_topics = ExpiringDict(
            max_age_seconds=120, max_len=50000)
        self._wildcard_capture = WildcardCapture(
            hostname=self.hostname, port=self.port,
            username=self.username, password=self.password,
            cert_ca=self.cert_ca)

    def setup(self, max_wait: float = 60):
        """Connect to Mosquitto, waiting for it to accept TLS connections.

        The previous approach probed the port with a raw TCP connect and closed
        it immediately, which made Mosquitto log "unexpected eof while
        reading" at every startup. Retrying the real TLS connection avoids
        that spurious error.
        """
        l.debug("Connecting MQTT client as %s", self.username)
        deadline = time.time() + max_wait
        while True:
            try:
                self.c.connect(host=self.hostname, port=self.port)
                self._wildcard_capture.start()
                return
            except OSError as ex:
                if time.time() >= deadline:
                    raise
                l.info("MQTT broker not ready yet (%s), retrying", ex)
                time.sleep(1)

    def start(self, max_wait: float = 60):
        """Connect and hand the paho network loop to its own thread.

        The periodic refresh thread publishes from a different thread. With
        ``loop()``/``loop_forever()`` in the main thread, paho's
        ``_packet_queue()`` calls ``loop_write()`` directly from the caller,
        so both threads can write into the same TLS socket and interleave
        records. ``loop_start()`` installs paho's network thread; publish
        calls only enqueue and that thread remains the sole writer.
        """
        self.setup(max_wait=max_wait)
        result = self.c.loop_start()
        if result != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(
                f"Unable to start the MQTT network loop: {result}")
        # Keep a reference because paho clears its private ``_thread`` from
        # the network thread's finally block. ``is_alive()`` then lets main()
        # restart the agent if a callback exception kills that thread.
        self._network_thread = self.c._thread

    def network_loop_alive(self) -> bool:
        return (self._network_thread is not None
                and self._network_thread.is_alive())

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            l.error("MQTT connection refused: %s", reason_code)
            return
        l.info("MQTT diagnostic route logging active (topic/namespace)")
        l.debug("Connected to broker, reason=%s", str(reason_code))
        # Keep subscriptions disjoint: subscribing to both specific topics and
        # "#" makes Mosquitto deliver matching messages twice, which looks like
        # a replay to the integrity checker.
        self.c.subscribe(
            [(NAT_TOPIC, 2), (APPLIANCE_MESSAGE_TOPICS, 2), (DISCONNECTION_TOPIC, 2),
             (APPLIANCE_SUBSCRIBE_TOPIC, 2), (AGENT_TOPIC, 2)])

    def _on_subscribe(self, client, userdata, mid, reason_codes, properties):
        l.debug("Subscribed to relevant topics")
        l.info("Re-loading connected device status.")
        self._issue_devices_discovery()
        self.process_pending_unbinds()

    def _on_message(self, client, userdata, msg):
        l.debug("Local MQTT: received message on topic %s", msg.topic)
        self._handle_message(topic=msg.topic, payload=msg.payload)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        l.debug("Disconnection detected. Reason: %s", str(reason_code))
        # If the client disconnected explicitly
        if reason_code == 0:
            pass
        else:
            # Otherwise, if the disconnection was not intentional, we probably had a connection drop.
            l.warning("Client has been disconnected. Connection will be re-attempted.")

    def setdown(self):
        self._wildcard_capture.stop()
        l.info("Disconnecting from mqtt broker")
        self.c.disconnect()
        l.debug("Stopping the MQTT looper.")
        self.c.loop_stop()
        self._network_thread = None
        l.info("MQTT Client has fully disconnected.")

    def _issue_devices_discovery(self) -> None:
        devices = dbhelper.get_all_devices()
        for d in devices:
            self._issue_device_get_all(device_uuid=d.uuid)
            self._maybe_request_ability(d.uuid)

    def _issue_device_get_all(self, device_uuid: str) -> None:
        device = dbhelper.get_device_by_uuid(device_uuid=device_uuid)
        msg, message_id = _build_mqtt_message(method="GET",
                                              namespace="Appliance.System.All",
                                              payload={},
                                              dev_key=device.owner_user.mqtt_key)
        self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)

    def _issue_device_get_ability(self, device_uuid: str) -> bool:
        """Request the ability document so profile matching has its facts."""
        device = dbhelper.get_device_by_uuid(device_uuid=device_uuid)
        if device is None or device.owner_user is None:
            return False
        if device.online_status != OnlineStatus.ONLINE:
            # Do not burn the retry cooldown on a device that cannot answer.
            return False
        owner = device.owner_user
        msg, _ = _build_mqtt_message(method="GET",
                                     namespace=_ABILITY_NAMESPACE,
                                     payload={},
                                     dev_key=owner.mqtt_key)
        self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)
        self._ability_request_ts[device_uuid] = time.time()
        l.info("Requested %s from device %s", _ABILITY_NAMESPACE, device_uuid)
        return True

    def _maybe_request_ability(self, device_uuid: str) -> bool:
        """Request the ability only when missing/stale, at most every cooldown."""
        now = time.time()
        last = self._ability_request_ts.get(device_uuid, 0)
        if now - last < _ABILITY_REQUEST_COOLDOWN_SECONDS:
            return False
        getter = getattr(dbhelper, 'get_device_ability', None)
        row = getter(device_uuid) if getter is not None else None
        if row is not None and row.updated_at is not None:
            stored = None
            if row.ability_json:
                try:
                    stored = json.loads(row.ability_json)
                except ValueError:
                    stored = None
            if isinstance(stored, dict) and stored:
                age = now - to_epoch(row.updated_at)
                if age < _ABILITY_REFRESH_INTERVAL_SECONDS:
                    return False
        return self._issue_device_get_ability(device_uuid)

    def refresh_stale_devices(self) -> List[str]:
        """Issue Appliance.System.All to every known device whose info is missing or older than the cache interval."""
        now = utcnow()
        refreshed = []
        for device in dbhelper.get_all_devices():
            last_update_ts = self._devices_sys_info_timestamp.get(device.uuid)
            if last_update_ts is None or (now - last_update_ts).total_seconds() > _DEVICE_UPDATE_CACHE_INTERVAL_SECONDS:
                self._issue_device_get_all(device.uuid)
                refreshed.append(device.uuid)
            self._maybe_request_ability(device.uuid)
        return refreshed

    def process_pending_unbinds(self) -> List[str]:
        """Announce removed devices so clients drop them instead of keeping ghosts.

        meross_iot only releases a device on an Appliance.Control.Unbind push;
        deleting it from the broker database alone leaves the HA entities behind.
        """
        published = []
        with self._lock:
            # Read the primitive values first: deleting a row commits, which
            # expires the ORM instances and makes later attribute reads raise
            # ObjectDeletedError.
            pending = [(row.device_uuid, row.user_id)
                       for row in dbhelper.get_pending_unbinds()]
            for device_uuid, user_id in pending:
                user = dbhelper.get_user_by_id(user_id)
                if user is None:
                    dbhelper.delete_pending_unbind(device_uuid)
                    continue
                msg, _ = _build_mqtt_message(
                    method="PUSH",
                    namespace="Appliance.Control.Unbind",
                    payload={},
                    dev_key=user.mqtt_key,
                    header_from=f"/appliance/{device_uuid}/publish")
                self.c.publish(topic=f"/app/{user.user_id}/subscribe",
                               payload=msg)
                dbhelper.delete_pending_unbind(device_uuid)
                l.info("Published unbind for device %s", device_uuid)
                published.append(device_uuid)
        return published

    def start_periodic_refresh(self, interval_seconds: int = _DEVICE_REFRESH_INTERVAL_SECONDS) -> Thread:
        def _loop():
            while True:
                time.sleep(interval_seconds)
                try:
                    self.refresh_stale_devices()
                    self.process_pending_unbinds()
                except Exception:
                    l.exception("Periodic device refresh failed")

        thread = Thread(target=_loop, name="device-refresh", daemon=True)
        thread.start()
        return thread

    def _clock_policy(self, device_uuid: str) -> ClockPolicy:
        """Resolve the optional clock block from the device's matched profile."""
        try:
            catalog = get_catalog()
            device = dbhelper.get_device_by_uuid(device_uuid=device_uuid)
            if device is None:
                return ClockPolicy()
            get_ability = getattr(dbhelper, 'get_device_ability', None)
            ability = get_ability(device_uuid) if get_ability is not None else None
            cache_key = (
                device_uuid,
                catalog.revision,
                getattr(ability, 'updated_at', None),
                getattr(device, 'device_type', None),
                getattr(device, 'sub_type', None),
            )
            cached = self._clock_policy_cache.get(cache_key)
            if cached is not None:
                return cached
            matches = match_devices(
                catalog, [device],
                lambda uuid: ability if uuid == device_uuid else None)
            descriptor = matches.get(device_uuid)
            profile_id = descriptor.get('id') if descriptor else None
            profile = catalog.profiles.get(profile_id)
            policy = ClockPolicy.from_profile(profile)
            self._clock_policy_cache[cache_key] = policy
            return policy
        except Exception:  # noqa: BLE001 - a clock policy must never break MQTT
            l.debug("Unable to resolve clock policy for %s", device_uuid,
                    exc_info=True)
            return ClockPolicy()

    def _observe_device_clock(self, device_uuid: str, header: dict,
                              user) -> None:
        """Track a device timestamp and actively sync after sustained drift."""
        def _sync(observed_uuid: str, received_at: int) -> None:
            self._publish_clock_sync(observed_uuid, user)

        try:
            self._clock_observer.observe(
                device_uuid, header, time.time(),
                self._clock_policy(device_uuid), _sync)
        except Exception:  # noqa: BLE001 - observation is best effort
            l.debug("Unable to track clock for device %s", device_uuid,
                    exc_info=True)

    def _publish_clock_sync(self, device_uuid: str, user) -> bool:
        """Send the current epoch to a device whose clock is persistently off."""
        now = int(time.time())
        msg, _ = _build_mqtt_message(
            method='PUSH', namespace=_CLOCK_NAMESPACE,
            payload={'clock': {'timestamp': now}},
            dev_key=user.mqtt_key,
            header_from=f"/appliance/{device_uuid}/publish",
            trigger_src='CloudControl')
        self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)
        l.info("Synced clock for device %s (now=%s)", device_uuid, now)
        return True

    def _handle_device_publication(self, device_uuid: str, topic: str, payload: dict):
        # Keep the device-scope recorder and also emit an explicit rx frame for
        # the unified all/wildcard modes. The capture layer deduplicates it
        # against the central hook.
        get_capture_manager().record(device_uuid, "rx", topic, payload)
        get_capture_manager().record_message(
            topic, payload, direction="rx", source="agent")
        # If the message comes from a known device, update its online status
        dbhelper.update_device_status(device_uuid=device_uuid, status=OnlineStatus.ONLINE)
        self._maybe_request_ability(device_uuid)

        user = dbhelper.find_user_owner_by_device_uuid(device_uuid)
        if user is None:
            l.warning("No user associated to device UUID %s, message will be skipped.", device_uuid)
            return

        # If this is the first time we see this device or if its cached info is old, update its channel status
        last_update_ts = self._devices_sys_info_timestamp.get(device_uuid)
        if last_update_ts is None or (utcnow() - last_update_ts).total_seconds() > _DEVICE_UPDATE_CACHE_INTERVAL_SECONDS:
            l.info("Update required for device %s Issuing SystemAll command to discover its channels "
                   "and supplementary data", device_uuid)
            self._issue_device_get_all(device_uuid)

        # For subdevices, we need to intercept BIND and UNBIND events as they are the only messages that carry the
        # subdevice_type information.
        # If the event is a Hub Bind/Unbind event, handle it accordingly
        if payload.get('header', {}).get('namespace', {}) == 'Appliance.Hub.Bind':
            for d in payload.get('payload').get('bind'):
                dbhelper.bind_subdevice(subdevice_type=d.get('deviceType'),
                                        subdevice_id=d.get('id'),
                                        hub_uuid=device_uuid)

        if payload.get('header', {}).get('namespace', {}) == 'Appliance.Hub.Unbind':
            for d in payload.get('payload').get('bind'):
                dbhelper.unbind_subdevice(subdevice_id=d.get('id'))

        # Cache the ability document. Besides being useful metadata for the app,
        # it lets us create the roller-shutter channel before System.All arrives.
        header = payload.get('header') or {}
        namespace = header.get('namespace', {})
        method = header.get('method', {})
        if namespace != _CLOCK_NAMESPACE:
            self._observe_device_clock(device_uuid, header, user)

        # Some devices require the broker to acknowledge their binding message in order to complete the process.
        if namespace == 'Appliance.Control.Bind' and method == 'SET':
            self._reply_to_bind(device_uuid, payload, user)

        # Newer MSS firmwares also expect their session configuration PUSH to be acknowledged.
        if namespace == 'Appliance.Control.ConsumptionConfig' and method == 'PUSH':
            self._reply_to_consumption_config(device_uuid, payload)
        if namespace == 'Appliance.System.Ability' and method == 'GETACK':
            self._store_device_ability(device_uuid, payload)

        if namespace == _CLOCK_NAMESPACE and method == 'PUSH':
            self._reply_to_clock_push(device_uuid, payload, user)

        # Cache cover state/calibration reported by the device. Adjustment is a
        # report/result, not a desired config; it is never replayed.
        if namespace in (_ROLLER_SHUTTER_POSITION_NS, _ROLLER_SHUTTER_STATE_NS) \
                and method in ('GETACK', 'PUSH'):
            set_status = getattr(dbhelper, 'set_roller_shutter_status', None)
            if set_status is not None:
                set_status(device_uuid=device_uuid, payload=payload.get('payload', {}) or {})
        elif namespace == _ROLLER_SHUTTER_ADJUST_NS and method in ('GETACK', 'PUSH'):
            set_adjust = getattr(dbhelper, 'set_roller_shutter_adjust', None)
            if set_adjust is not None:
                set_adjust(device_uuid=device_uuid, payload=payload.get('payload', {}) or {})
        elif namespace == _ROLLER_SHUTTER_CONFIG_NS and method in ('GETACK', 'PUSH'):
            # Calibration publishes the resulting timings. Persist them so the
            # broker cache and the integration number entities stay fresh.
            config = (payload.get('payload', {}) or {}).get('config')
            entries = config if isinstance(config, list) else [config] if isinstance(config, dict) else []
            set_config = getattr(dbhelper, 'set_roller_shutter_config', None)
            if set_config is not None:
                for entry in entries:
                    if isinstance(entry, dict):
                        set_config(device_uuid=device_uuid, config=entry)

        # Forward the device publication to the app channel. Cloud-compatible
        # clients wait for command ACKs on the "from" topic carried in the
        # header (`/app/<userId>-<appId>/subscribe`), while pushes are read on
        # `/app/<userId>/subscribe`; publish to both when they differ.
        l.debug("Local MQTT -> Local MQTT: forwarding push notification received from device %s to user %s",
                device_uuid, user)
        header = payload.get("header") or {}
        response_topic = None
        if header.get("method") in _ACK_METHODS:
            response_topic = self._app_response_topics.pop(
                header.get("messageId"), None)
        topics = _app_forward_topics(
            user.user_id, payload, response_topic)
        l.debug("Forwarding device %s %s %s to %s", device_uuid,
                header.get("method"), header.get("namespace"), topics)
        for topic in topics:
            get_capture_manager().record_message(
                topic, payload, direction="app", source="agent")
            self.c.publish(topic=topic, payload=json.dumps(payload))

        # In case there is a bridged remote connection, forward the event to the remote broker as well
        if self.bridging_enabled:
            self._forward_message_to_remote(bridge_uuid=device_uuid, topic=topic,
                                            payload=json.dumps(payload).encode("utf8"))

    @staticmethod
    def _validate_timezone(tz_name: Optional[str]) -> Optional[str]:
        if not tz_name:
            l.info("No device timezone configured: devices will not receive Appliance.System.Time")
            return None
        try:
            build_time_rules(tz_name, start_ts=int(time.time()), years=1)
        except ValueError:
            l.error("Unknown timezone '%s': device time sync disabled", tz_name)
            return None
        return tz_name

    def _sync_device_timezone(self, device_uuid: str, device_time: Optional[dict], dev_key: str) -> bool:
        """Push the configured timezone (with DST rules) to a device reporting a missing/different one.

        The Meross cloud does this on every connection; power-metering devices keep reporting zero
        electricity/consumption values until they receive it. Returns True when a message was published.
        """
        if not needs_time_sync(device_time, self.device_timezone):
            return False
        now = time.time()
        last_attempt = self._timezone_sync_attempts.get(device_uuid)
        if last_attempt is not None and now - last_attempt < _TIMEZONE_SYNC_COOLDOWN_SECONDS:
            l.debug("Timezone sync for device %s attempted recently, skipping", device_uuid)
            return False
        reported = (device_time or {}).get('timezone')
        l.info("Device %s reports timezone %r, pushing %s", device_uuid, reported, self.device_timezone)
        msg, _ = _build_mqtt_message(method="SET",
                                              namespace="Appliance.System.Time",
                                              payload=build_time_payload(self.device_timezone, now_ts=int(now)),
                                              dev_key=dev_key)
        self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)
        self._timezone_sync_attempts[device_uuid] = now
        return True

    def _store_device_ability(self, device_uuid: str,
                              payload: dict) -> bool:
        """Cache a non-empty ability document, whatever its delivery path."""
        body = payload.get('payload', {}) or {}
        ability = body.get('ability', body)
        if not isinstance(ability, dict) or not ability:
            l.warning("Ignoring empty Appliance.System.Ability from device %s",
                      device_uuid)
            return False
        set_ability = getattr(dbhelper, 'set_device_ability', None)
        if set_ability is not None:
            set_ability(device_uuid=device_uuid, ability=ability)
        l.info("Stored Appliance.System.Ability for device %s (%d namespaces)",
               device_uuid, len(ability))
        if _ROLLER_SHUTTER_STATE_NS in ability:
            dbhelper.update_device_channel(
                device_uuid=device_uuid, channel_id=0)
        return True

    @staticmethod
    def _session_reply(message: dict, payload: dict) -> bytes:
        """Reply with the incoming header, as the Meross session layer does."""
        header = dict((message.get('header') or {}))
        header['triggerSrc'] = 'CloudControl'
        return json.dumps({'header': header, 'payload': payload}).encode('utf-8')

    def _reply_to_bind(self, device_uuid: str, payload: dict, user) -> bool:
        """Acknowledge the device registration with its original message id."""
        header = payload.get('header') or {}
        message_id = header.get('messageId')
        if not isinstance(message_id, str) or not message_id:
            l.warning("Ignoring Bind SET without a valid messageId from %s", device_uuid)
            return False
        msg, _ = _build_mqtt_message(
            method='SETACK', namespace='Appliance.Control.Bind', payload={},
            dev_key=user.mqtt_key,
            header_from=f"/appliance/{device_uuid}/publish",
            message_id=message_id, trigger_src='CloudControl')
        self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)
        l.info("Acknowledged Bind SET for device %s", device_uuid)
        return True

    def _reply_to_consumption_config(self, device_uuid: str, payload: dict) -> bool:
        """Acknowledge the session configuration PUSH with the same payload."""
        if payload.get('header', {}).get('method') != 'PUSH':
            return False
        msg = self._session_reply(payload, payload.get('payload') or {})
        self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)
        l.info("Replied to ConsumptionConfig PUSH for device %s", device_uuid)
        return True

    def _reply_to_clock_push(self, device_uuid: str, payload: dict,
                             user) -> bool:
        """Reply to a boot-relative Clock PUSH with the current epoch time."""
        policy = self._clock_policy(device_uuid)
        if not policy.enabled:
            l.debug("Clock sync disabled for device %s", device_uuid)
            return False
        clock = (payload.get('payload') or {}).get('clock') or {}
        timestamp = clock.get('timestamp')
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
            l.warning("Ignoring invalid Clock PUSH from device %s: %r",
                      device_uuid, timestamp)
            return False
        now = int(time.time())
        if abs(now - int(timestamp)) <= policy.sync_after_s:
            l.debug("Clock for device %s is already current (%s)", device_uuid,
                    timestamp)
            return False
        msg = self._session_reply(
            payload, {'clock': {'timestamp': now}})
        self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)
        l.info("Replied to Clock PUSH for device %s (device=%s, now=%s)",
               device_uuid, timestamp, now)
        return True

    def _handle_message_to_agent(self, topic: str, payload: dict) -> None:
        # Try to guess the channels from the system_all payload
        namespace = payload.get('header', {}).get('namespace', None)
        method = payload.get('header', {}).get('method', None)
        from_appliance = payload.get('header', {}).get('from', None)
        header = payload.get('header') or {}
        message_id = header.get('messageId')
        target = self._app_response_topics.pop(message_id, None) if message_id else None
        if target is not None:
            get_capture_manager().record_message(
                target, payload, direction="app", source="agent")
            self.c.publish(topic=target, payload=json.dumps(payload))

        if namespace == 'Appliance.System.All' and method == 'GETACK':
            # Retrieve appliance uuid
            match = APPLIANCE_PUBLISH_TOPIC_RE.fullmatch(from_appliance)
            appliance_uuid = match.group(1)

            # Retrieve system_all info
            system = payload.get('payload', {}).get('all', {}).get('system', None)
            if system is None:
                l.warning("Missing or invalid payload Appliance.System.All payload: could not find system attribute")
                return

            # Update device info
            hardware = system.get('hardware')
            firmware = system.get('firmware')
            device_time = system.get('time')
            device = dbhelper.get_device_by_uuid(device_uuid=appliance_uuid)
            device.device_type = hardware.get('type')
            device.sub_type = hardware.get('subType')
            device.hdware_version = hardware.get('version')
            device.fmware_version = firmware.get('version')
            device.domain = f"{firmware.get('server')}:{firmware.get('port')}"
            # Receiving this publication proves the device is connected to the
            # broker. Do not copy system.online.status: firmware can report 0
            # when it is not bound to the Meross cloud, which would mark a
            # perfectly reachable local device offline in the HTTP device list.
            device.online_status = OnlineStatus.ONLINE
            device.local_ip = firmware.get('innerIp')
            dbhelper.update_device(device)

            # Like the Meross cloud, make sure the device knows its timezone (needed for power metering)
            self._sync_device_timezone(appliance_uuid, device_time, device.owner_user.mqtt_key)

            digest = payload.get('payload', {}).get('all', {}).get('digest', None)
            if digest is None:
                l.warning("Missing or invalid payload Appliance.System.All payload: could not find digest attribute")
            else:
                hub_data = digest.get("hub")
                if hub_data is not None:
                    subdevices_data = hub_data.get('subdevice', [])
                    self._update_hub_subdevices(hub_device=device, subdevices_data=subdevices_data)

                # Guess channels and Store Appliance info on DB
                togglex_switches = digest.get('togglex')
                roller_switches = (digest.get('rollershutter') or digest.get('rollerShutter')
                                   or digest.get('cover') or digest.get('rollerShutterState'))
                if isinstance(roller_switches, dict):
                    roller_switches = [roller_switches]

                # Guess by togglex
                if togglex_switches is not None and len(togglex_switches) > 0:
                    l.debug("Guessing channels via togglex")
                    for d in togglex_switches:
                        channel_id = d.get('channel')
                        dbhelper.update_device_channel(device_uuid=appliance_uuid, channel_id=channel_id)
                elif roller_switches:
                    l.debug("Guessing roller-shutter channels from System.All digest")
                    for d in roller_switches:
                        if isinstance(d, dict):
                            channel_id = int(d.get('channel', 0) or 0)
                        else:
                            channel_id = 0
                        dbhelper.update_device_channel(device_uuid=appliance_uuid, channel_id=channel_id)
                elif (device.device_type or '').lower() in _ROLLER_SHUTTER_TYPES:
                    # MRS100 and siblings are roller shutters even when their
                    # System.All digest carries no explicit channel list.
                    dbhelper.update_device_channel(device_uuid=appliance_uuid, channel_id=0)
                else:
                    l.warning("Could not guess the channels for device uuid %s", appliance_uuid)

            # Update the last update timestamp
            ts = utcnow()
            l.info("Setting last update timestamp to %s for device %s", ts, appliance_uuid)
            self._devices_sys_info_timestamp[device.uuid] = ts

            # Emulate the cloud-side persistence of roller shutter timing.
            self._reapply_roller_shutter_config(appliance_uuid)

            if self.bridging_enabled:
                self._get_or_create_bridge(device_uuid=device.uuid)

        elif namespace == _ABILITY_NAMESPACE and method == 'GETACK':
            match = APPLIANCE_PUBLISH_TOPIC_RE.fullmatch(from_appliance or '')
            if match is None:
                l.warning("Unable to identify the device for an "
                          "Appliance.System.Ability response")
                return
            self._store_device_ability(match.group(1), payload)

        elif namespace == 'Appliance.System.Time' and method == 'SETACK':
            match = APPLIANCE_PUBLISH_TOPIC_RE.fullmatch(from_appliance or '')
            l.info("Device %s acknowledged the timezone update", match.group(1) if match else from_appliance)

    def _handle_device_disconnected(self, payload: dict) -> None:
        if payload.get("event") != "disconnect":
            l.warning("Invalid or unhandled event received: %s", payload.get("event"))
            return
        data = payload.get("data")
        client_id = data.get("client_id")
        username = data.get("username")
        address = data.get("address")
        reason = data.get("reason")
        l.debug("Broker reported client %s (username: %s, ip: %s) disconnected for reason %s", client_id, username,
                address, str(reason))

        # Only proceed if the client-id belongs to a hw device
        device_match = _CLIENTID_RE.fullmatch(client_id)
        if device_match:
            uuid = device_match.group(1)
            if dbhelper.get_device_by_uuid(device_uuid=uuid) is None:
                # The device was forgotten while its MQTT session was open.
                l.info("Device %s disconnected after being forgotten", uuid)
            else:
                dbhelper.update_device_status(
                    device_uuid=uuid, status=OnlineStatus.OFFLINE)
                l.info("Device %s has disconnected from broker", uuid)

            # Clear last timestamp update
            if uuid in self._devices_sys_info_timestamp:
                del self._devices_sys_info_timestamp[uuid]
            self._cover_config_reapply_ts.pop(uuid, None)
            self._ability_request_ts.pop(uuid, None)
            self._clock_observer.forget(uuid)
            self._clock_policy_cache = {
                key: value for key, value in self._clock_policy_cache.items()
                if key[0] != uuid}

            # Stop the corresponding bridge
            bridge = self._bridges.get(uuid)
            if bridge is not None:
                l.debug("Stopping and Removing device MQTT-Bridge: %s", uuid)
                bridge.stop()
                del self._bridges[uuid]
            else:
                l.debug("No MQTT Bridge found for device %s, nothing to stop.", uuid)

    def _remember_app_response(self, device_uuid: str, payload: dict) -> None:
        """Remember where the requesting client waits for the response.

        Devices answer with ``header.from = /appliance/<uuid>/publish``, so the
        app response topic can only come from the original request.
        """
        header = payload.get('header') or {}
        if header.get('method') not in ('GET', 'SET'):
            return
        message_id = header.get('messageId')
        if not isinstance(message_id, str) or not message_id:
            return
        owner = dbhelper.find_user_owner_by_device_uuid(device_uuid)
        if owner is None:
            return
        origin = header.get('from')
        target = _owner_app_topic(owner.user_id, origin)
        if target is None and origin == '/_agent':
            # Raw diagnostic frames can use the agent identity; the device
            # answers on /_agent, so expose that reply on the user push topic.
            target = f"/app/{owner.user_id}/subscribe"
        if target is not None:
            self._app_response_topics[message_id] = target
            l.debug("Tracking response topic for message %s (device %s): %s",
                    message_id, device_uuid, target)

    def _handle_app_to_device_message(self, device_uuid: str, payload: dict) -> None:
        """Observe commands that the app/HA publishes to a device.

        The MRS100 stores little or no roller-shutter timing itself: the
        official cloud re-applies signalOpen/signalClose. We persist the
        desired config here and replay it after System.All/reconnect.
        """
        self._remember_app_response(device_uuid, payload)
        header = payload.get('header', {}) or {}
        get_capture_manager().record(
            device_uuid, "tx", header.get("from") or "app", payload)
        if header.get('from') == '/_agent':
            return
        if header.get('namespace') != _ROLLER_SHUTTER_CONFIG_NS:
            return
        if header.get('method') != 'SET':
            return
        set_config = getattr(dbhelper, 'set_roller_shutter_config', None)
        if set_config is None:
            return
        config = (payload.get('payload', {}) or {}).get('config')
        if isinstance(config, dict):
            set_config(device_uuid=device_uuid, config=config)
        elif isinstance(config, list):
            for entry in config:
                if isinstance(entry, dict):
                    set_config(device_uuid=device_uuid, config=entry)

    def _reapply_roller_shutter_config(self, device_uuid: str) -> None:
        """Replay persisted roller-shutter timing to the device, rate-limited."""
        find_user = getattr(dbhelper, 'find_user_owner_by_device_uuid', None)
        get_configs = getattr(dbhelper, 'get_roller_shutter_configs', None)
        if find_user is None or get_configs is None:
            return
        user = find_user(device_uuid)
        if user is None:
            return
        rows = get_configs(device_uuid)
        if not rows:
            return
        now = time.time()
        if now - self._cover_config_reapply_ts.get(device_uuid, 0) < _COVER_CONFIG_REAPPLY_COOLDOWN_SECONDS:
            return
        for row in rows:
            try:
                config = json.loads(row.payload_json)
            except Exception:
                config = {'channel': row.channel,
                          'signalOpen': row.signal_open,
                          'signalClose': row.signal_close}
            msg, _ = _build_mqtt_message(
                method='SET', namespace=_ROLLER_SHUTTER_CONFIG_NS,
                payload={'config': config}, dev_key=user.mqtt_key,
                header_from='/_agent')
            self.c.publish(topic=f"/appliance/{device_uuid}/subscribe", payload=msg)
            l.info("Re-applied roller-shutter config to device %s channel %s",
                   device_uuid, config.get('channel', row.channel))
        self._cover_config_reapply_ts[device_uuid] = now

    def _check_device_message_integrity(self, device_uuid: str, payload: dict) -> bool:
        owner = dbhelper.find_user_owner_by_device_uuid(device_uuid)
        if owner is None:
            ok, reason = False, "unknown_device"
        else:
            ok, reason = mqtt_integrity.evaluate(device_uuid, payload, owner.mqtt_key)
        if ok:
            return True
        if mqtt_integrity.should_log(device_uuid, reason):
            l.warning("MQTT integrity check failed for device %s (%s, mode=%s)",
                      device_uuid, reason, mqtt_integrity.MODE)
        return not mqtt_integrity.enforced()

    def _log_mqtt_route(self, topic: str, payload: bytes) -> None:
        """Expose the exact topic and namespace for the diagnostic period."""
        header = {}
        try:
            data = json.loads(payload)
            if isinstance(data, dict) and isinstance(data.get("header"), dict):
                header = data["header"]
        except (TypeError, ValueError):
            pass
        namespace = header.get("namespace")
        method = header.get("method")
        if topic == AGENT_TOPIC or namespace == "Appliance.Control.Electricity":
            l.info("MQTT route topic=%s namespace=%s method=%s messageId=%s",
                   topic, namespace, method, header.get("messageId"))

    def _handle_message(self, topic: str, payload: bytes):
        self._log_mqtt_route(topic, payload)
        try:
            parsed = json.loads(payload)
            if isinstance(parsed, dict):
                get_capture_manager().record_message(
                    topic, parsed, source="agent")
        except (TypeError, ValueError):
            pass
        try:
            # Handling DISCONNECTION control messages
            disconnection_match = DISCONNECTION_TOPIC_RE.match(topic)
            if disconnection_match is not None:
                p = json.loads(payload)
                self._handle_device_disconnected(payload=p)
                return

            # Handling NATTED messages if bridging is enabled
            if self.bridging_enabled:
                match = _NAT_RE.fullmatch(topic)
                if match is not None:
                    nat_table_index = match.group(1)
                    nat_entry = self._nat_table.get(nat_table_index)
                    if nat_entry is None:
                        l.error("Invalid _NAT_ address received. Message will be discarded.")
                        return
                    original_topic = nat_entry.get("original_from_attribute")
                    originating_bridge_uuid = nat_entry.get("originating_bridge_uuid")
                    #p = json.loads(payload)
                    #p['header']['from'] = original_topic
                    #original_payload = json.dumps(p).encode('utf8')
                    self._forward_message_to_remote(topic=original_topic, payload=payload,
                                                    bridge_uuid=originating_bridge_uuid)
                    return

            # App/HA -> device commands. The agent already subscribes to this
            # topic; observe roller-shutter config without interfering.
            sub_match = APPLIANCE_SUBSCRIBE_TOPIC_RE.fullmatch(topic)
            if sub_match is not None:
                p = json.loads(payload)
                self._handle_app_to_device_message(device_uuid=sub_match.group(1), payload=p)
                return

            # Handling messages pushed to APPLIANCE publication topics
            match = APPLIANCE_PUBLISH_TOPIC_RE.fullmatch(topic)
            if match is not None:
                device_uuid = match.group(1)
                p = json.loads(payload)
                if not self._check_device_message_integrity(device_uuid, p):
                    return
                self._handle_device_publication(device_uuid=device_uuid, topic=topic, payload=p)
                return

            # Handling messages pushed to /_agent dedicated topic
            if topic == AGENT_TOPIC:
                p = json.loads(payload)
                from_device = (p.get('header') or {}).get('from')
                origin_match = APPLIANCE_PUBLISH_TOPIC_RE.fullmatch(from_device or '')
                if origin_match is not None and not self._check_device_message_integrity(
                        origin_match.group(1), p):
                    return
                self._handle_message_to_agent(topic=topic, payload=p)
                return

        except Exception as ex:
            l.exception("An error occurred while handling a message received on topic %s", str(topic))

    def _get_or_create_bridge(self, device_uuid: str) -> BrokerDeviceBridge:
        bridge: BrokerDeviceBridge = self._bridges.get(device_uuid)
        if bridge is None:
            l.info("Creating MQTT bridge for device %s", device_uuid)
            # Retrieve device info
            device = dbhelper.get_device_by_uuid(device_uuid=device_uuid)
            bridge = BrokerDeviceBridge(broker=self,
                                        device_uuid=device_uuid,
                                        device_client_id=device.client_id,
                                        meross_device_mac=device.mac,
                                        meross_user_id=str(device.user_id),
                                        meross_key=device.owner_user.mqtt_key)
            bridge.start()
            self._bridges[device_uuid] = bridge
        return bridge

    def forward_device_command_locally(self, topic: str, payload: bytes, originating_bridge_uuid: str):
        # When a device receives a command from Meross Cloud, we need to forward it to the local broker.
        # In order to send back the ACK to that command, we apply masquerading NAT, so that we can later
        # intercept the responses to such messages and forward them to the remote broker
        with self._lock:
            message_data = json.loads(payload)
            from_attribute = message_data.get('header', {}).get('from', None)

            # Generate nat entry and store the original "address" into the nat table
            rand_uuid = str(uuid.uuid4())
            nat_entry = f"/_nat_/{rand_uuid}"
            self._nat_table[rand_uuid] = {
                "original_from_attribute": from_attribute,
                "originating_bridge_uuid": originating_bridge_uuid
            }

            # Replace the original address with the natted one and submit the message locally
            message_data['header']['from'] = nat_entry
            newdata = json.dumps(message_data).encode('utf8')
            l.debug("Device Bridge (%s) -> Local MQTT, topic: %s, message: %s", originating_bridge_uuid, str(topic),
                    str(newdata))
            self.c.publish(topic=topic, payload=newdata)

    def _forward_message_to_remote(self, topic: str, payload: bytearray, bridge_uuid: str):
        bridge = self._get_or_create_bridge(device_uuid=bridge_uuid)
        if bridge is not None:
            bridge.send_message(topic=topic, payload=payload)
        else:
            l.debug("Bridge creation failed for device %s", bridge_uuid)

    def _update_hub_subdevices(self, hub_device: Device, subdevices_data: List[Dict]) -> None:
        l.debug("Updating subdevices for hub %s (%s)", hub_device.uuid, hub_device.dev_name)
        # Add newly discovered subdevices
        for d in subdevices_data:
            subdevice_id = d.get('id')
            subdevice_type = guess_subdevice_type(d)
            subdevice = dbhelper.get_subdevice_by_id(subdevice_id)
            if subdevice is None:
                l.info("Found new subdevice %s belonging to hub %s (%s)", subdevice_id, hub_device.uuid,
                       hub_device.dev_name)
                subdevice = dbhelper.bind_subdevice(subdevice_type=subdevice_type, subdevice_id=subdevice_id,
                                                    hub_uuid=hub_device.uuid)
            if (subdevice.sub_device_type is None or subdevice.sub_device_type == 'unknown') and subdevice_type is not None:
                l.warning("Subdevice %s was of unknown, but from update data looks like an %s."
                          "From now on, this subdevice is treated as an %s.", subdevice_id,
                          subdevice_type, subdevice_type)
                subdevice.sub_device_type = subdevice_type
                dbhelper.update_subdevice(subdevice)

        # Remove old subdevices that were not listed any longer
        current_devices_ids = {x.get('id') for x in subdevices_data}
        for d in hub_device.child_subdevices:
            if d.sub_device_id not in current_devices_ids:
                l.warning("Removing subdevice %s from hub %s (%s)", d.sub_device_id, hub_device.uuid,
                          hub_device.dev_name)
                dbhelper.unbind_subdevice(subdevice_id=d.sub_device_id)


def main():
    # Parse Args
    args = parse_args()
    if args.debug:
        set_logger_level(logging.DEBUG)

    # Init or setup DB
    init_db()

    # Online statuses are reset in cont-init before mosquitto starts. Resetting
    # here would erase the ONLINE status that devices set while authenticating
    # during the add-on startup.

    if args.password_file:
        try:
            password = load_secret(args.password_file)
        except AgentSecretError as err:
            l.error("Unable to read the Local Agent secret: %s", err)
            raise SystemExit(1)
    else:
        password = args.password

    # This fork is local-only. Ignore any legacy enable_meross_link value
    # that may remain in an existing database.
    b = Broker(hostname=args.host,
               port=args.port,
               username=args.username,
               password=password,
               cert_ca=args.cert_ca,
               enable_bridging=False,
               device_timezone=args.timezone)
    b.start_periodic_refresh()

    reconnect_interval = 10  # [seconds]
    while True:
        try:
            b.start()
            # paho owns the network loop and reconnects by itself. The main
            # thread only supervises the loop and handles shutdown signals.
            while b.network_loop_alive():
                time.sleep(1)
            l.error("MQTT network loop stopped; restarting the agent")
        except KeyboardInterrupt:
            l.warning("Keyboard interrupt received, exiting.")
            b.setdown()
            return
        except Exception:
            l.exception("An unhandled error occurred")
        b.setdown()
        time.sleep(reconnect_interval)


if __name__ == '__main__':
    main()
