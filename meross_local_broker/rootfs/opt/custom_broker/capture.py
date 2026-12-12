# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0)
"""Opt-in MQTT frame capture and profile draft generation.

Sessions are written under /data/capture with restricted permissions. Frames
are sanitized before being persisted: secrets are dropped, identifiers are
pseudonymized with the installation key and message ids are never stored.
A draft aggregates the observed namespaces, methods and payload shapes; it is
a starting point for a human author, not an active profile.

The control endpoints run in the API process while frames are observed by the
broker agent process. A small ``current.json`` control file names the active
session; the agent follows it and appends frames, and the API derives status
from the same files. Only frames of the captured device are kept.
"""
from __future__ import annotations

import hashlib
import io
import json
import fcntl
import os
import re
import secrets
import shutil
import time
import zipfile
from typing import Any, Dict, Optional

import yaml

from logger import get_logger
from log_redaction import redact_text, redact_user_id

_LOG = get_logger(__name__)

CAPTURE_DIR = "/data/capture"
DEFAULT_DURATION_S = 300
DEFAULT_MAX_BYTES = 100_000_000
MAX_BYTES = 2_000_000_000
MIN_FREE_BYTES = 200_000_000
DISK_CHECK_INTERVAL_S = 5.0
_SECRET_KEYS = {
    "sign", "messageid", "key", "token", "mqttkey", "password",
    "wifipassword", "ssid", "bindid",
}
_PROFILE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_CURRENT_FILE = "current.json"
_WILDCARD_READY_FILE = "wildcard.ready"


def _control_path(directory: str) -> str:
    return os.path.join(directory, _CURRENT_FILE)


def _read_control(directory: str) -> Optional[Dict[str, Any]]:
    try:
        with open(_control_path(directory), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _write_control(directory: str, session: "CaptureSession",
                   force: bool = False) -> None:
    """Publish the active session for the other process.

    A late stop from the recorder must not overwrite a session that the API
    has already replaced, unless it targets the same session.
    """
    existing = _read_control(directory)
    if not force and existing is not None and \
            existing.get("session_id") != session.session_id:
        return
    path = _control_path(directory)
    temporary = path + ".tmp"
    data = {
        "session_id": session.session_id,
        "stopped_at": session.stopped_at,
        "reason": session.reason,
    }
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(data, handle)
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in _SECRET_KEYS:
                continue
            if isinstance(key, str) and key.lower() in ("userid", "user_id") \
                    and isinstance(item, (int, str)) \
                    and not isinstance(item, bool):
                result[key] = redact_user_id(item)
                continue
            result[key] = _sanitize(item)
        return result
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def _frame_namespace(payload: Any) -> Any:
    header = payload.get("header") if isinstance(payload, dict) else None
    return header.get("namespace") if isinstance(header, dict) else None


def sanitize(value: Any) -> Any:
    """Public wrapper for callers that return device data to the admin UI."""
    return _sanitize(value)


def _is_known_topic(topic: str) -> bool:
    """Topics captured by the ordinary non-wildcard diagnostic mode."""
    return (
        topic.startswith("/appliance/")
        or topic.startswith("/app/")
        or topic == "/_agent"
        or topic.startswith("/_nat_/")
        or topic == "$SYS/client-disconnections"
    )


_EXPORT_UUID_RE = re.compile(r"\b[0-9A-Za-z]{32}\b")
_EXPORT_MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")
_EXPORT_IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_EXPORT_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_EXPORT_SECRET_RE = re.compile(
    r'(?i)"(?:sign|key|token|mqttkey|password|wifipassword|ssid|bindid)"\s*:')


def scan_export_text(text: str) -> list[str]:
    """Return categories of raw sensitive values still present in an export."""
    findings = []
    if _EXPORT_UUID_RE.search(text):
        findings.append("uuid")
    if _EXPORT_MAC_RE.search(text):
        findings.append("mac")
    if any(value not in {"127.0.0.1", "0.0.0.0", "255.255.255.255"}
           for value in _EXPORT_IP_RE.findall(text)):
        findings.append("ip")
    if _EXPORT_EMAIL_RE.search(text):
        findings.append("email")
    if _EXPORT_SECRET_RE.search(text):
        findings.append("secret-key")
    return findings


def _device_tag(device_uuid: str) -> str:
    """Stable, non-reversible tag shared by the API and broker processes."""
    value = str(device_uuid or "").strip().lower().encode("utf8")
    return hashlib.sha256(value).hexdigest()[:16] if value else ""


def _infer_field(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return {
            "type": "object",
            "fields": {key: _infer_field(item) for key, item in value.items()},
        }
    if isinstance(value, list):
        item = value[0] if value else None
        return {"type": "array", "items": _infer_field(item)}
    if isinstance(value, bool):
        return {"type": "boolean"}
    if isinstance(value, int):
        return {"type": "integer"}
    if isinstance(value, float):
        return {"type": "number"}
    return {"type": "string"}


class CaptureSession:
    """One on-disk capture session shared by the API and broker processes."""

    def __init__(self, directory: str, device: Dict[str, Any],
                 duration_s: int, max_bytes: int, session_id: str,
                 clock=time.time, scope: str = "device") -> None:
        self.directory = directory
        self.clock = clock
        self.session_id = session_id
        self.started_at = clock()
        self.deadline = (
            None if duration_s <= 0 else self.started_at + duration_s)
        self.max_bytes = max_bytes
        self._last_disk_check = 0.0
        self.stopped_at: Optional[float] = None
        self.reason: Optional[str] = None
        device_uuid = str(device.get("uuid") or "")
        self.device_tag = _device_tag(device_uuid)
        device = _sanitize(dict(device))
        device["uuid"] = redact_text(device_uuid)
        self.metadata = {
            "schema_version": 1,
            "session_id": self.session_id,
            "device": device,
            "device_tag": self.device_tag,
            "started_at": self.started_at,
            "deadline": self.deadline,
            "max_bytes": self.max_bytes,
            "scope": scope if scope in ("device", "all", "wildcard") else "device",
            "stopped_at": None,
            "reason": None,
        }
        self.scope = self.metadata["scope"]
        os.makedirs(self.directory, mode=0o700, exist_ok=True)
        os.chmod(self.directory, 0o700)
        self.metadata_path = os.path.join(directory, "session.json")
        self.frames_path = os.path.join(directory, "frames.jsonl")
        self.ready_path = os.path.join(directory, _WILDCARD_READY_FILE)
        self._frames = self._count_frames()
        self._write_metadata()

    @classmethod
    def load(cls, directory: str, clock=time.time) -> "CaptureSession":
        path = os.path.join(directory, "session.json")
        with open(path, "r", encoding="utf-8") as handle:
            metadata = json.load(handle)
        if not isinstance(metadata, dict):
            raise ValueError("Invalid capture session")
        session = cls.__new__(cls)
        session.directory = directory
        session.clock = clock
        session.session_id = str(
            metadata.get("session_id") or os.path.basename(directory))
        session.started_at = float(metadata.get("started_at") or 0)
        deadline = metadata.get("deadline")
        session.deadline = float(deadline) if deadline is not None else None
        session.max_bytes = int(metadata.get("max_bytes") or DEFAULT_MAX_BYTES)
        session._last_disk_check = 0.0
        stopped_at = metadata.get("stopped_at")
        session.stopped_at = (
            float(stopped_at) if stopped_at is not None else None)
        session.reason = metadata.get("reason")
        session.scope = str(metadata.get("scope") or "device")
        if session.scope not in ("device", "all", "wildcard"):
            session.scope = "device"
        session.metadata = metadata
        session.device_tag = str(metadata.get("device_tag") or "")
        session.metadata_path = path
        session.frames_path = os.path.join(directory, "frames.jsonl")
        session.ready_path = os.path.join(directory, _WILDCARD_READY_FILE)
        session._frames = session._count_frames()
        return session

    def _count_frames(self) -> int:
        try:
            with open(self.frames_path, "r", encoding="utf-8") as handle:
                return sum(1 for _ in handle)
        except OSError:
            return 0

    def _size(self) -> int:
        try:
            return os.path.getsize(self.frames_path)
        except OSError:
            return 0

    def _write_metadata(self) -> None:
        temporary = self.metadata_path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(self.metadata, handle, indent=1)
        os.chmod(temporary, 0o600)
        os.replace(temporary, self.metadata_path)

    def active(self) -> bool:
        return self.stopped_at is None

    def record(self, direction: str, topic: str, payload: Dict[str, Any],
               ) -> None:
        if not self.active():
            return
        now = self.clock()
        if self.deadline is not None and now >= self.deadline:
            self.stop("duration")
            return
        if now - self._last_disk_check >= DISK_CHECK_INTERVAL_S:
            self._last_disk_check = now
            try:
                free = shutil.disk_usage(self.directory).free
            except OSError:
                free = None
            if free is not None and free < MIN_FREE_BYTES:
                self.stop("disk")
                return
        header = payload.get("header") if isinstance(payload, dict) else None
        header = header if isinstance(header, dict) else {}
        safe_header = _sanitize(header)
        message_id = header.get("messageId")
        dedupe = None
        if message_id:
            dedupe = hashlib.sha256(
                f"{message_id}\0{topic}\0{header.get('namespace')}\0"
                f"{header.get('method')}".encode("utf-8")).hexdigest()[:16]
        frame = {
            "ts": round(now - self.started_at, 3),
            "dir": direction,
            "topic": redact_text(topic),
            "namespace": header.get("namespace"),
            "method": header.get("method"),
            "header": safe_header,
            "payload": _sanitize(payload.get("payload")
                                 if isinstance(payload, dict) else None),
        }
        if dedupe:
            frame["dedupe"] = dedupe
        line = json.dumps(frame, separators=(",", ":"))
        if self._size() + len(line) > self.max_bytes:
            self.stop("size")
            return
        # Several capture taps can observe the same publish (central hook,
        # device publication, app forward, probe). Keep one copy per
        # message/topic even across processes. The redacted header drops
        # messageId, so compare the derived dedupe fingerprint instead.
        with open(self.frames_path, "a+", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                if dedupe:
                    handle.seek(0)
                    for existing in handle:
                        try:
                            previous = json.loads(existing)
                        except (TypeError, ValueError):
                            continue
                        if previous.get("dedupe") == dedupe:
                            return
                handle.write(line + "\n")
                handle.flush()
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)
        os.chmod(self.frames_path, 0o600)
        self._frames += 1

    def stop(self, reason: str) -> None:
        if not self.active():
            return
        self.stopped_at = self.clock()
        self.reason = reason
        self.metadata.update({
            "stopped_at": self.stopped_at,
            "reason": reason,
        })
        self._write_metadata()
        _write_control(os.path.dirname(self.directory), self)
        try:
            os.unlink(self.ready_path)
        except OSError:
            pass
        _LOG.info("Capture %s stopped (%s, %d frames)",
                  self.session_id, reason, self._count_frames())

    def wildcard_ready(self) -> bool:
        try:
            with open(self.ready_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return isinstance(data, dict) and \
                data.get("session_id") == self.session_id
        except (OSError, ValueError, TypeError):
            return False

    def status(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "active": self.active(),
            "scope": self.scope,
            "wildcard_ready": self.wildcard_ready(),
            "frames": self._count_frames(),
            "bytes": self._size(),
            "reason": self.reason,
            "started_at": self.started_at,
            "stopped_at": self.stopped_at,
            "deadline": self.deadline,
            "elapsed_s": round(
                (self.stopped_at or self.clock()) - self.started_at, 3),
            "max_bytes": self.max_bytes,
        }


class CaptureManager:
    """At most one active capture session at a time.

    Every process derives the session from disk, so starting a capture from
    the API process is visible to the broker agent that records the frames.
    """

    def __init__(self, directory: str = CAPTURE_DIR,
                 clock=time.time) -> None:
        self.directory = directory
        self.clock = clock
        self.session: Optional[CaptureSession] = None

    def _refresh(self) -> Optional[CaptureSession]:
        control = _read_control(self.directory)
        if control is None:
            self.session = None
            return None
        session_id = control.get("session_id")
        if not isinstance(session_id, str) or not session_id or \
                session_id != os.path.basename(session_id):
            self.session = None
            return None
        session = self.session
        if session is None or session.session_id != session_id:
            path = os.path.join(self.directory, session_id)
            try:
                session = CaptureSession.load(path, clock=self.clock)
            except (OSError, ValueError, TypeError, KeyError):
                self.session = None
                return None
            self.session = session
        stopped_at = control.get("stopped_at")
        if stopped_at is not None and session.active():
            session.stopped_at = float(stopped_at)
            session.reason = control.get("reason")
        return session

    def start(self, device: Dict[str, Any], duration_s: int = DEFAULT_DURATION_S,
              max_bytes: int = DEFAULT_MAX_BYTES,
              scope: str = "device") -> Dict[str, Any]:
        if scope not in ("device", "all", "wildcard"):
            raise ValueError("Invalid capture scope")
        if scope == "device" and str(device.get("uuid") or "") == "":
            raise ValueError("Missing device uuid")
        current = self._refresh()
        if current is not None and current.active():
            current.stop("restarted")
        session_id = time.strftime(
            "%Y%m%dT%H%M%SZ", time.gmtime(self.clock())) + \
            f"-{secrets.token_hex(3)}"
        directory = os.path.join(self.directory, session_id)
        duration = 0 if duration_s in (None, 0) else max(0, int(duration_s))
        self.session = CaptureSession(
            directory, device,
            duration,
            max(1024, min(int(max_bytes), MAX_BYTES)),
            session_id=session_id,
            clock=self.clock,
            scope=scope)
        _write_control(self.directory, self.session, force=True)
        _LOG.info("Capture %s started for %s", self.session.session_id,
                  device.get("type"))
        return self.session.status()

    def stop(self) -> Optional[Dict[str, Any]]:
        session = self._refresh()
        if session is None:
            return None
        session.stop("user")
        return session.status()

    def status(self) -> Optional[Dict[str, Any]]:
        session = self._refresh()
        return session.status() if session is not None else None

    def clear_wildcard_ready(self, session_id: str) -> None:
        session = self._refresh()
        if session is None or session.session_id != session_id:
            return
        try:
            os.unlink(session.ready_path)
        except OSError:
            pass

    def mark_wildcard_ready(self, session_id: str) -> bool:
        """Publish the capture subscriber's readiness for the API handshake."""
        session = self._refresh()
        if session is None or not session.active() or \
                session.scope != "wildcard" or session.session_id != session_id:
            return False
        temporary = session.ready_path + ".tmp"
        try:
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump({"session_id": session_id, "ready_at": time.time()},
                          handle)
            os.chmod(temporary, 0o600)
            os.replace(temporary, session.ready_path)
            return True
        except OSError:
            return False

    def wait_wildcard_ready(self, session_id: str, timeout: float = 5.0) -> bool:
        """Wait until the dedicated wildcard subscriber has its SUBACK."""
        deadline = time.monotonic() + max(0.0, float(timeout))
        while time.monotonic() < deadline:
            session = self._refresh()
            if session is not None and session.active() and \
                    session.scope == "wildcard" and \
                    session.session_id == session_id and session.wildcard_ready():
                return True
            time.sleep(0.05)
        return False

    def record_message(self, topic: str, payload: Dict[str, Any],
                       direction: Optional[str] = None,
                       source: str = "legacy") -> None:
        """Record any MQTT message for an opt-in all-topic diagnostic session."""
        try:
            session = self._refresh()
            if session is None or not session.active() or session.scope not in (
                    "all", "wildcard"):
                return
            if session.scope == "wildcard" and source == "agent":
                # The dedicated wildcard subscriber owns this session.
                return
            if session.scope == "all" and not _is_known_topic(topic):
                return
            if direction is None:
                if topic.startswith("/appliance/") and topic.endswith("/publish"):
                    direction = "rx"
                elif topic.startswith("/appliance/"):
                    direction = "tx"
                elif topic == "/_agent":
                    direction = "agent"
                elif topic.startswith("/app/"):
                    direction = "app"
                else:
                    direction = "internal"
            _LOG.info("Capture all frame topic=%s namespace=%s direction=%s",
                      topic, _frame_namespace(payload), direction)
            session.record(direction, topic, payload)
        except Exception as ex:  # noqa: BLE001 - capture is best effort
            _LOG.warning("Capture message failed: %s", ex)

    def record(self, device_uuid: str, direction: str, topic: str,
               payload: Dict[str, Any]) -> None:
        try:
            session = self._refresh()
            if session is None or not session.active():
                _LOG.info("Capture skipped topic=%s namespace=%s direction=%s: no active session",
                          topic, _frame_namespace(payload), direction)
                return
            if session.scope in ("all", "wildcard"):
                return
            if session.device_tag and \
                    _device_tag(str(device_uuid)) != session.device_tag:
                _LOG.info("Capture skipped topic=%s namespace=%s direction=%s: device tag mismatch",
                          topic, _frame_namespace(payload), direction)
                return
            _LOG.info("Capture frame topic=%s namespace=%s direction=%s",
                      topic, _frame_namespace(payload), direction)
            session.record(direction, topic, payload)
        except Exception as ex:  # noqa: BLE001 - capture is best effort
            _LOG.warning("Capture record failed: %s", ex)

    def _read_frames(self, session: CaptureSession) -> Optional[bytes]:
        try:
            with open(session.frames_path, "rb") as handle:
                data = handle.read()
        except OSError:
            return None
        if data and not data.endswith(b"\n"):
            # A recorder may be in the middle of an append: drop the partial
            # last line so the archive stays valid JSONL.
            cut = data.rfind(b"\n")
            data = data[:cut + 1] if cut >= 0 else b""
        return data

    def delete_session(self, session: CaptureSession) -> None:
        """Delete a capture session and its control pointer."""
        session_id = session.session_id
        try:
            shutil.rmtree(session.directory)
        except OSError as err:
            _LOG.warning("Unable to delete capture %s: %s", session_id, err)
            return
        control = _read_control(self.directory)
        if control is not None and control.get("session_id") == session_id:
            try:
                os.unlink(_control_path(self.directory))
            except OSError:
                pass
        if self.session is session:
            self.session = None
        _LOG.info("Capture %s deleted", session_id)

    def export_zip(self) -> tuple[str, bytes]:
        """Bundle the session metadata, frames and draft for download."""
        session = self._refresh()
        if session is None:
            raise ValueError("No capture session")
        # The UI disables Download while a capture is active, but the API is
        # also a public boundary: never emit a ZIP whose metadata still says
        # the session is running.
        if session.active():
            session.stop("export")
        frames_data = self._read_frames(session) or b""
        draft_data = b""
        draft_path = os.path.join(session.directory, "draft.yaml")
        try:
            with open(draft_path, "rb") as handle:
                draft_data = handle.read()
        except OSError:
            pass
        scan_text = (
            json.dumps(session.metadata) + "\n" +
            frames_data.decode("utf-8", "replace") + "\n" +
            draft_data.decode("utf-8", "replace")
        )
        findings = scan_export_text(scan_text)
        if findings:
            raise ValueError(
                "capture contains unsanitized export data: "
                + ", ".join(sorted(findings)))
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as bundle:
            bundle.writestr(
                "session.json", json.dumps(session.metadata, indent=1))
            bundle.writestr("frames.jsonl", frames_data)
            draft_path = os.path.join(session.directory, "draft.yaml")
            if not os.path.exists(draft_path):
                device = session.metadata.get("device")
                device_type = (device or {}).get("type") \
                    if isinstance(device, dict) else None
                if isinstance(device_type, str) and \
                        _PROFILE_ID_RE.fullmatch(device_type):
                    try:
                        self.build_draft(device_type)
                    except (OSError, ValueError):
                        pass
            if os.path.exists(draft_path):
                with open(draft_path, "r", encoding="utf-8") as handle:
                    bundle.writestr("draft.yaml", handle.read())
        name = f"capture-{session.session_id}.zip"
        self.delete_session(session)
        return name, buffer.getvalue()

    def build_draft(self, device_type: str) -> Dict[str, Any]:
        session = self._refresh()
        if session is None:
            raise ValueError("No capture session")
        if not _PROFILE_ID_RE.fullmatch(device_type or ""):
            raise ValueError("Invalid device type")
        namespaces: Dict[str, Dict[str, Any]] = {}
        if os.path.exists(session.frames_path):
            with open(session.frames_path, "r", encoding="utf-8") as handle:
                for line in handle:
                    try:
                        frame = json.loads(line)
                    except ValueError:
                        continue
                    namespace = frame.get("namespace")
                    if not isinstance(namespace, str):
                        continue
                    entry = namespaces.setdefault(namespace, {
                        "methods": set(), "fields": {}})
                    method = frame.get("method")
                    if isinstance(method, str):
                        entry["methods"].add(method)
                    payload = frame.get("payload")
                    if isinstance(payload, dict):
                        for key, value in payload.items():
                            entry["fields"].setdefault(
                                key, _infer_field(value))
        draft = {
            "schema_version": 2,
            "profile": {
                "id": f"draft.{device_type}",
                "version": "0.1.0",
                "requires_engine": ">=2.2",
                "description": "Brouillon généré depuis une capture.",
            },
            "match": {"type": [device_type]},
            "payloads": {
                namespace: {
                    "methods": sorted(entry["methods"]),
                    "fields": entry["fields"],
                }
                for namespace, entry in sorted(namespaces.items())
                if entry["methods"]
            },
            "entities": [],
        }
        path = os.path.join(session.directory, "draft.yaml")
        header = (
            "# Brouillon généré depuis une capture. Compléter les entités\n"
            "# puis déplacer le fichier dans /data/device_profiles.\n")
        text = header + yaml.safe_dump(
            draft, sort_keys=False, allow_unicode=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(path, 0o600)
        return {
            "path": path,
            "yaml": text,
            "namespaces": len(draft["payloads"]),
            "frames": session._count_frames(),
        }


_manager: Optional[CaptureManager] = None

def get_capture_manager() -> CaptureManager:
    global _manager
    if _manager is None:
        _manager = CaptureManager()
    return _manager
