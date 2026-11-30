"""Golden-frame test for the MRS100 Config PUSH observed after calibration."""
from __future__ import annotations

import json
import unittest
from unittest import mock

import broker_agent
import profile_engine
from profiles import ProfileCatalog
from test_profiles import PROFILES
from test_mrs100_roller_shutter import DEVICE_UUID, FakeDbHelper, make_broker


class Mrs100ConfigPushTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = ProfileCatalog(str(PROFILES))
        data = catalog.profiles["meross.mrs100"]
        meta = profile_engine.ProfileMeta(
            id="meross.mrs100",
            version=data["profile"]["version"],
            source="test",
            digest=None,
            requires_engine=None,
            data=data,
        )
        cls.compiled = profile_engine.compile_profile(meta)

    def test_config_is_push_only(self):
        methods = self.compiled.namespaces[
            "Appliance.RollerShutter.Config"].methods
        self.assertIn("PUSH", methods)
        self.assertNotIn("GET", methods)
        self.assertNotIn("GETACK", methods)

    def test_calibration_pushes_config_and_position(self):
        runtime = profile_engine.DeviceRuntime("mrs100-test", self.compiled)
        runtime.dispatch("Appliance.RollerShutter.Adjust", "PUSH",
                         {"adjust": [{"channel": 0, "status": 0}]})
        runtime.dispatch("Appliance.RollerShutter.Config", "PUSH", {
            "config": [{
                "channel": 0,
                "autoAdjust": 1,
                "lmTime": 1795737138,
                "signalOpen": 21600,
                "signalClose": 20600,
            }],
        })
        runtime.dispatch("Appliance.RollerShutter.Position", "PUSH",
                         {"position": [{"channel": 0, "position": 100}]})

        self.assertNotIn("calibration_status", runtime.entities)
        self.assertEqual(
            runtime.entities["open_duration"].values["value"], 21.6)
        self.assertEqual(
            runtime.entities["close_duration"].values["value"], 20.6)
        self.assertEqual(
            runtime.entities["position"].values["value"], 100)

    def test_backlight_entities_are_declared_without_zero_level(self):
        self.assertIn("backlight", self.compiled.entities)
        self.assertIn("backlight_level", self.compiled.entities)
        level = self.compiled.entities["backlight_level"]
        self.assertEqual(level.min_value, 1)
        self.assertEqual(level.max_value, 100)
        self.assertEqual(level.mode, "slider")
        self.assertNotIn("stop_calibration", self.compiled.entities)


class Mrs100ConfigPushPersistenceTest(unittest.TestCase):
    def test_config_push_is_persisted(self):
        db = FakeDbHelper()
        broker = make_broker()
        payload = {
            "header": {
                "namespace": "Appliance.RollerShutter.Config",
                "method": "PUSH",
                "from": f"/appliance/{DEVICE_UUID}/publish",
            },
            "payload": {"config": [{
                "channel": 0,
                "autoAdjust": 1,
                "lmTime": 1795981751,
                "signalOpen": 22200,
                "signalClose": 20900,
            }]},
        }
        with mock.patch.object(broker_agent, "dbhelper", db):
            broker._handle_device_publication(
                DEVICE_UUID,
                f"/appliance/{DEVICE_UUID}/publish",
                payload,
            )

        self.assertEqual(db.configs[0]["signalOpen"], 22200)
        self.assertEqual(db.configs[0]["signalClose"], 20900)
        self.assertEqual(db.configs[0]["autoAdjust"], 1)


if __name__ == "__main__":
    unittest.main()
