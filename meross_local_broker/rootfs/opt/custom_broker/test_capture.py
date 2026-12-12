# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
"""Tests for the opt-in capture mode.

Run with: python3 -m unittest test_capture
"""

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from capture import CaptureManager


class Clock:
    def __init__(self):
        self.now = 1_763_546_400.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


UUID = "0123456789abcdef0123456789abcdef"


def payload(namespace, method, body, message_id="m1"):
    return {
        "header": {
            "messageId": message_id,
            "namespace": namespace,
            "method": method,
            "sign": "deadbeef",
            "from": f"/appliance/{UUID}/publish",
        },
        "payload": body,
    }


class CaptureTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.clock = Clock()
        self.manager = CaptureManager(
            str(Path(self.temporary.name) / "capture"), clock=self.clock)
        self.manager.start({"uuid": UUID, "type": "mrs100"})

    def frames(self):
        session = self.manager.session
        path = Path(session.directory) / "frames.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text().splitlines()]

    def test_record_failure_is_logged(self):
        self.manager.start({"uuid": UUID, "type": "mrs100"})
        session = self.manager.session
        with patch.object(session, "record", side_effect=RuntimeError("boom")):
            with self.assertLogs(level="WARNING") as logs:
                self.manager.record(
                    UUID, "rx", f"/appliance/{UUID}/publish",
                    payload("Appliance.System.All", "GETACK", {}))
        self.assertTrue(any("Capture record failed" in line
                            for line in logs.output))

    def test_frames_are_sanitized(self):
        self.manager.record(UUID, "rx", f"/appliance/{UUID}/publish",
                            payload("Appliance.RollerShutter.Position",
                                    "GETACK",
                                    {"channel": 0, "position": 42,
                                     "key": "secret",
                                     "mac": "AA:BB:CC:DD:EE:FF"}))

        frame = self.frames()[0]
        self.assertEqual(frame["namespace"],
                         "Appliance.RollerShutter.Position")
        self.assertEqual(frame["method"], "GETACK")
        self.assertEqual(frame["payload"]["position"], 42)
        self.assertNotIn("key", frame["payload"])
        self.assertNotIn("sign", frame)
        self.assertNotIn("messageId", frame)
        self.assertIn("header", frame)
        self.assertEqual(frame["header"]["namespace"],
                         "Appliance.RollerShutter.Position")
        self.assertEqual(frame["header"]["method"], "GETACK")
        self.assertNotIn("sign", frame["header"])
        self.assertNotIn("messageId", frame["header"])
        raw = json.dumps(frame)
        self.assertNotIn(UUID, raw)
        self.assertNotIn("AA:BB:CC:DD:EE:FF", raw)

    def test_session_metadata_is_redacted(self):
        session = self.manager.session
        metadata = json.loads(
            (Path(session.directory) / "session.json").read_text())
        self.assertNotEqual(metadata["device"]["uuid"], UUID)
        self.assertEqual(metadata["device"]["type"], "mrs100")

    def test_duration_limit_stops_the_capture(self):
        self.clock.advance(301)
        self.manager.record(UUID, "rx", "topic",
                            payload("Appliance.Test", "PUSH", {"value": 1}))

        status = self.manager.status()
        self.assertFalse(status["active"])
        self.assertEqual(status["reason"], "duration")
        self.assertEqual(self.frames(), [])

    def test_unlimited_duration_keeps_the_capture_active(self):
        self.manager.start(
            {"uuid": UUID, "type": "mrs100"}, duration_s=0,
            max_bytes=10_000_000)
        self.clock.advance(10_000)
        self.manager.record(UUID, "rx", "topic", payload(
            "Appliance.Test", "PUSH", {"value": 1}))

        status = self.manager.status()
        self.assertTrue(status["active"])
        self.assertIsNone(status["deadline"])
        self.assertGreaterEqual(status["elapsed_s"], 10_000)
        self.assertEqual(len(self.frames()), 1)

    def test_disk_guard_stops_the_capture(self):
        with patch("capture.shutil.disk_usage") as usage:
            usage.return_value.free = 1024
            self.manager.start(
                {"uuid": UUID, "type": "mrs100"}, duration_s=0)
            self.manager.record(UUID, "rx", "topic", payload(
                "Appliance.Test", "PUSH", {"value": 1}))

        status = self.manager.status()
        self.assertFalse(status["active"])
        self.assertEqual(status["reason"], "disk")

    def test_status_exposes_the_limits(self):
        status = self.manager.start(
            {"uuid": UUID, "type": "mrs100"}, duration_s=0,
            max_bytes=50_000_000)
        self.assertIsNone(status["deadline"])
        self.assertEqual(status["max_bytes"], 50_000_000)

    def test_size_limit_stops_the_capture(self):
        self.manager.start(
            {"uuid": UUID, "type": "mrs100"}, max_bytes=1024)
        self.manager.record(UUID, "rx", "topic", payload(
            "Appliance.Test", "PUSH", {"blob": "x" * 2000}))

        status = self.manager.status()
        self.assertFalse(status["active"])
        self.assertEqual(status["reason"], "size")

    def test_restart_stops_the_previous_session(self):
        first = self.manager.status()["session_id"]
        self.manager.start({"uuid": UUID, "type": "mrs100"})
        second = self.manager.status()["session_id"]

        self.assertNotEqual(first, second)

    def test_draft_aggregates_namespaces_and_fields(self):
        self.manager.record(UUID, "rx", "topic", payload(
            "Appliance.RollerShutter.Position", "GETACK",
            {"channel": 0, "position": 42, "state": 1}))
        self.manager.record(UUID, "rx", "topic", payload(
            "Appliance.RollerShutter.Position", "PUSH",
            {"channel": 0, "position": 20, "state": 2}))
        self.manager.record(UUID, "tx", "topic", payload(
            "Appliance.RollerShutter.State", "SET",
            {"channel": 0, "state": 1}))

        result = self.manager.build_draft("mrs100")

        self.assertEqual(result["namespaces"], 2)
        draft_path = Path(result["path"])
        text = draft_path.read_text()
        self.assertIn("draft.mrs100", text)
        self.assertIn("Appliance.RollerShutter.Position", text)
        self.assertIn("methods:", text)
        self.assertIn("position:", text)

    def test_draft_rejects_an_invalid_type(self):
        with self.assertRaises(ValueError):
            self.manager.build_draft("Not A Type!")

    def test_a_second_process_records_into_the_active_session(self):
        # The broker agent creates its manager at startup, before the API
        # process starts a capture.
        recorder = CaptureManager(self.manager.directory, clock=self.clock)
        recorder.record(UUID, "rx", f"/appliance/{UUID}/publish",
                        payload("Appliance.RollerShutter.State", "PUSH",
                                {"channel": 0, "state": 2}))

        status = self.manager.status()
        self.assertTrue(status["active"])
        self.assertEqual(status["frames"], 1)
        self.assertGreater(status["bytes"], 0)
        self.assertEqual(len(self.frames()), 1)

    def test_stop_from_the_controller_stops_the_recorder(self):
        recorder = CaptureManager(self.manager.directory, clock=self.clock)
        recorder.record(UUID, "rx", "topic",
                        payload("Appliance.Test", "PUSH", {"value": 1}))
        self.manager.stop()

        recorder.record(UUID, "rx", "topic",
                        payload("Appliance.Test", "PUSH", {"value": 2}))

        status = recorder.status()
        self.assertFalse(status["active"])
        self.assertEqual(status["reason"], "user")
        self.assertEqual(status["frames"], 1)

    def test_frames_from_other_devices_are_ignored(self):
        self.manager.record("f" * 32, "rx", "topic",
                            payload("Appliance.Test", "PUSH", {"value": 1}))

        self.assertEqual(self.manager.status()["frames"], 0)

    def test_export_zip_contains_session_frames_and_draft(self):
        self.manager.record(UUID, "rx", "topic", payload(
            "Appliance.RollerShutter.Position", "PUSH",
            {"channel": 0, "position": 20}))
        name, content = self.manager.export_zip()

        self.assertTrue(name.startswith("capture-"))
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            self.assertEqual(
                set(archive.namelist()),
                {"session.json", "frames.jsonl", "draft.yaml"})
            frames = archive.read("frames.jsonl").decode("utf-8")
            self.assertIn("Appliance.RollerShutter.Position", frames)
            self.assertNotIn(UUID, frames)
            self.assertIn("draft.mrs100",
                          archive.read("draft.yaml").decode("utf-8"))

    def test_export_deletes_the_session(self):
        self.manager.record(UUID, "rx", "topic",
                            payload("Appliance.Test", "PUSH", {"value": 1}))
        directory = Path(self.manager.session.directory)

        self.manager.export_zip()

        self.assertFalse(directory.exists())
        self.assertIsNone(self.manager.status())
        self.assertFalse(
            (Path(self.manager.directory) / "current.json").exists())

    def test_export_zip_drops_a_partial_last_frame(self):
        self.manager.record(UUID, "rx", "topic",
                            payload("Appliance.Test", "PUSH", {"value": 1}))
        with open(self.manager.session.frames_path, "ab") as handle:
            handle.write(b'{"ts":0,"dir":"rx"')

        _, content = self.manager.export_zip()

        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            frames = archive.read("frames.jsonl").decode("utf-8")
        self.assertEqual(len(frames.splitlines()), 1)

    def test_restart_from_the_controller_rebinds_the_recorder(self):
        recorder = CaptureManager(self.manager.directory, clock=self.clock)
        recorder.record(UUID, "rx", "topic",
                        payload("Appliance.Test", "PUSH", {"value": 1}))
        self.manager.start({"uuid": UUID, "type": "mrs100"})
        recorder.record(UUID, "rx", "topic",
                        payload("Appliance.Test", "PUSH", {"value": 2}))

        status = self.manager.status()
        self.assertTrue(status["active"])
        self.assertEqual(status["frames"], 1)
        self.assertEqual(recorder.status()["session_id"],
                         status["session_id"])

    def test_record_logs_electricity_topic_and_namespace(self):
        payload_data = payload(
            "Appliance.Control.Electricity", "GETACK",
            {"electricity": {"channel": 0, "power": 3}})
        with self.assertLogs("capture", level="INFO") as captured:
            self.manager.record(UUID, "rx", f"/appliance/{UUID}/publish",
                                 payload_data)
        messages = "\n".join(captured.output)
        self.assertIn("/appliance/", messages)
        # Source log lines keep device identifiers for the admin UI.
        self.assertIn(UUID, messages)
        self.assertIn("Appliance.Control.Electricity", messages)
        self.assertIn("direction=rx", messages)

    def test_export_stops_an_active_session(self):
        self.manager.record(UUID, "rx", "topic",
                            payload("Appliance.Test", "PUSH", {"value": 1}))
        self.assertTrue(self.manager.status()["active"])

        _, content = self.manager.export_zip()

        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            metadata = json.loads(archive.read("session.json"))
        self.assertIsNotNone(metadata["stopped_at"])
        self.assertEqual(metadata["reason"], "export")
        self.assertIsNone(self.manager.status())

    def test_all_scope_records_messages_for_any_topic(self):
        self.manager.start({"uuid": UUID, "type": "mrs100"}, scope="all")
        frame_payload = payload("Appliance.Control.Electricity", "GETACK",
                                {"electricity": {"channel": 0, "power": 3}})
        self.manager.record_message("/appliance/another-device/publish",
                                    frame_payload)
        frames = self.frames()
        self.assertEqual(1, len(frames))
        self.assertEqual("rx", frames[0]["dir"])
        self.assertEqual("Appliance.Control.Electricity",
                         frames[0]["namespace"])

    def test_device_scope_ignores_all_message_recorder(self):
        frame_payload = payload("Appliance.Control.Electricity", "GETACK", {})
        self.manager.record_message("/appliance/another-device/publish",
                                    frame_payload)
        self.assertEqual([], self.frames())

    def test_session_metadata_carries_scope(self):
        self.manager.start({"uuid": UUID, "type": "mrs100"}, scope="all")
        metadata = json.loads(
            (Path(self.manager.session.directory) / "session.json").read_text())
        self.assertEqual("all", metadata["scope"])

    def test_all_scope_can_start_without_a_device(self):
        status = self.manager.start({}, scope="all")
        self.assertTrue(status["active"])
        self.assertEqual("all", self.manager.session.scope)

    def test_record_message_keeps_the_app_direction(self):
        self.manager.start({}, scope="all")
        self.manager.record_message(
            "/app/1-app/subscribe",
            payload("Appliance.Control.Electricity", "GETACK", {}),
            direction="app")
        frame = self.frames()[0]
        self.assertEqual("app", frame["dir"])
        self.assertTrue(frame["topic"].startswith("/app/"))

    def test_wildcard_scope_records_an_arbitrary_topic(self):
        manager = self.manager
        manager.start({}, scope="wildcard")
        manager.record_message(
            "/custom/arbitrary", payload("Appliance.Test.Custom", "PUSH", {}))
        frame = self.frames()[0]
        self.assertEqual(frame["topic"], "/custom/arbitrary")
        self.assertEqual(frame["dir"], "internal")

    def test_all_scope_ignores_unknown_topics(self):
        self.manager.start({}, scope="all")
        self.manager.record_message(
            "/custom/arbitrary", payload("Appliance.Test.Custom", "PUSH", {}))
        self.assertEqual([], self.frames())

    def test_wildcard_ready_marker_is_per_session(self):
        status = self.manager.start({}, scope="wildcard")
        session_id = status["session_id"]
        self.assertFalse(self.manager.status()["wildcard_ready"])
        self.assertTrue(self.manager.mark_wildcard_ready(session_id))
        self.assertTrue(
            self.manager.wait_wildcard_ready(session_id, timeout=0.2))
        self.assertTrue(self.manager.status()["wildcard_ready"])
        self.manager.stop()
        self.assertFalse(self.manager.status()["active"])

    def test_agent_capture_path_is_ignored_during_wildcard(self):
        self.manager.start({}, scope="wildcard")
        frame = payload("Appliance.Test.Custom", "PUSH", {})
        self.manager.record_message(
            "/custom/agent", frame, source="agent")
        self.assertEqual([], self.frames())
        self.manager.record_message(
            "/custom/wildcard", frame, source="wildcard")
        self.assertEqual(1, len(self.frames()))

    def test_duplicate_message_topic_is_recorded_once(self):
        self.manager.start({}, scope="wildcard")
        frame = payload("Appliance.Test.Custom", "PUSH", {})
        self.manager.record_message("/custom/arbitrary", frame)
        self.manager.record_message("/custom/arbitrary", frame)
        self.manager.record_message(
            "/custom/arbitrary", frame, direction="rx")
        self.assertEqual(1, len(self.frames()))

    def test_meross_uuid_and_user_id_are_redacted(self):
        meross_uuid = "mss310test00000000000000000000h1"
        self.manager.start({"uuid": meross_uuid, "type": "mss310"},
                           scope="all")
        self.manager.record_message(
            f"/appliance/{meross_uuid}/publish",
            payload("Appliance.Control.ToggleX", "PUSH",
                    {"userId": 1, "togglex": []}))
        raw = json.dumps(self.frames())
        self.assertNotIn(meross_uuid, raw)
        self.assertNotIn('"userId": 1', raw)
        self.assertIn("/appliance/uuid-", raw)
        self.assertIn("user-", raw)

    def test_export_refuses_unsanitized_identifiers(self):
        raw_line = json.dumps({
            "topic": "/appliance/mss310test00000000000000000000h1/publish",
            "header": {"namespace": "Appliance.Test", "method": "PUSH"},
            "payload": {},
        })
        with open(Path(self.manager.session.directory) / "frames.jsonl",
                  "a", encoding="utf-8") as handle:
            handle.write(raw_line + "\n")
        with self.assertRaises(ValueError):
            self.manager.export_zip()


if __name__ == "__main__":
    unittest.main()
