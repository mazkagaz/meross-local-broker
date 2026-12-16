# Modified or added for the MXSH0 issue #192 regression tests.
"""Golden-frame regression tests for the MXSH0 diffuser profile."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import profile_engine
from profiles import ProfileCatalog

HERE = Path(__file__).parent
PROFILES = HERE / "device_profiles"
FRAMES = HERE / "test_data" / "msxh0_frames.jsonl"


class Mxsh0CaptureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = ProfileCatalog(str(PROFILES))
        data = catalog.profiles["meross.msxh0"]
        meta = profile_engine.ProfileMeta(
            id="meross.msxh0",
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

    def test_profile_version_is_2026_12_2(self):
        self.assertEqual(self.compiled.errors, [])
        self.assertEqual(self.compiled.version, "2026.12.2")

    def test_captured_frames_update_spray_and_light(self):
        runtime = profile_engine.DeviceRuntime("mxsh0-test", self.compiled)
        for frame in self.frames:
            runtime.dispatch(frame["namespace"], frame["method"],
                             frame["payload"])

        values = runtime.entities["light"].values
        self.assertEqual(values["onoff"], 1)
        self.assertEqual(values["brightness"], 40)
        self.assertEqual(values["rgb"], 16711680)
        spray = runtime.entities["spray"].values
        self.assertEqual(spray["onoff"], False)
        self.assertEqual(runtime.entities["spray_mode"].values["value"], 0)

    def test_profile_has_no_tank_entity(self):
        self.assertEqual(set(self.compiled.entities),
                         {"spray", "spray_mode", "light"})

    def test_light_commands_are_capacity_5_with_fallback(self):
        commands = self.compiled.entities["light"].commands
        self.assertEqual(commands["set_rgb"].payload, {
            "channel": "$channel",
            "light": {
                "onoff": 1,
                "rgb": "$value",
                "luminance": "$brightness",
                "capacity": 5,
            },
        })
        self.assertEqual(commands["set_rgb_fallback"].payload, {
            "channel": "$channel",
            "light": {"onoff": 1, "rgb": "$value", "capacity": 1},
        })
        self.assertEqual(commands["set_brightness"].payload["light"]["capacity"], 4)
