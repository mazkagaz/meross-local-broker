"""Golden-frame test for the MRS100 Config PUSH observed after calibration."""
from __future__ import annotations

import unittest

import profile_engine
from profiles import ProfileCatalog
from test_profiles import PROFILES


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

        self.assertEqual(
            runtime.entities["calibration_status"].values["value"], 0)
        self.assertEqual(
            runtime.entities["open_duration"].values["value"], 21.6)
        self.assertEqual(
            runtime.entities["close_duration"].values["value"], 20.6)
        self.assertEqual(
            runtime.entities["position"].values["value"], 100)


if __name__ == "__main__":
    unittest.main()
