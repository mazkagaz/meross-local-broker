"""Golden-frame regressions for the MSS110 ToggleX capture (2026-11-29)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import profile_engine
from profiles import ProfileCatalog

HERE = Path(__file__).parent
PROFILES = HERE / "device_profiles"
FRAMES = HERE / "test_data" / "mss110_frames.jsonl"


class Mss110CaptureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = ProfileCatalog(str(PROFILES))
        data = catalog.profiles["meross.mss"]
        meta = profile_engine.ProfileMeta(
            id="meross.mss",
            version=data["profile"]["version"],
            source="test",
            digest=None,
            requires_engine=None,
            data=data,
        )
        cls.compiled = profile_engine.compile_profile(meta)
        cls.frames = [
            json.loads(line)
            for line in FRAMES.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def test_captured_pushes_drive_the_switch_state(self):
        runtime = profile_engine.DeviceRuntime("mss110-test", self.compiled)
        states = []
        for frame in self.frames:
            if frame["method"] != "PUSH":
                continue
            runtime.dispatch(
                frame["namespace"], frame["method"], frame["payload"])
            states.append(runtime.entities["switch"].values["onoff"])
        self.assertEqual(states, [0, 1, 0, 1, 0, 1])

    def test_captured_set_commands_use_togglex_objects(self):
        sets = [frame for frame in self.frames if frame["method"] == "SET"]
        self.assertEqual(len(sets), 4)
        for frame in sets:
            self.assertIsInstance(frame["payload"]["togglex"], dict)
            self.assertEqual(frame["payload"]["togglex"]["channel"], 0)
            self.assertIn(frame["payload"]["togglex"]["onoff"], (0, 1))
            self.assertEqual(
                frame["header"]["triggerSrc"], "_BrokerAppClient")

    def test_profile_commands_match_the_captured_set_shape(self):
        commands = self.compiled.entities["switch"].commands
        self.assertEqual(commands["turn_on"].payload, {
            "togglex": {"channel": "$channel", "onoff": 1},
        })
        self.assertEqual(commands["turn_off"].payload, {
            "togglex": {"channel": "$channel", "onoff": 0},
        })

    def test_captured_pushes_use_togglex_arrays(self):
        pushes = [frame for frame in self.frames if frame["method"] == "PUSH"]
        self.assertTrue(pushes)
        for frame in pushes:
            self.assertIsInstance(frame["payload"]["togglex"], list)
            self.assertEqual(frame["payload"]["togglex"][0]["channel"], 0)

    def test_togglex_capture_has_no_get_getack_or_setack_frames(self):
        methods = {
            frame["method"] for frame in self.frames
            if frame["namespace"] == "Appliance.Control.ToggleX"
        }
        self.assertEqual(methods, {"SET", "PUSH"})

    def test_new_capture_header_is_sanitized(self):
        for frame in self.frames:
            self.assertIn("topic", frame)
            self.assertIn("header", frame)
            self.assertNotIn("sign", frame)
            self.assertNotIn("messageId", frame)
            self.assertNotIn("sign", frame["header"])
            self.assertNotIn("messageId", frame["header"])
            self.assertTrue(frame["header"]["namespace"])
            self.assertTrue(frame["header"]["method"])
            self.assertTrue(frame["header"]["from"])

        raw = FRAMES.read_text(encoding="utf-8")
        self.assertNotIn("sign", raw)
        self.assertNotIn("messageId", raw)


if __name__ == "__main__":
    unittest.main()
