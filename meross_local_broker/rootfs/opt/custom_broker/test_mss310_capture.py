"""Golden values from the real MSS310 Electricity responses (2026-11-29)."""
from __future__ import annotations

import unittest

import profile_engine
from profiles import ProfileCatalog
from test_profiles import PROFILES


class Mss310CaptureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = ProfileCatalog(str(PROFILES))
        data = catalog.profiles["meross.mss310"]
        meta = profile_engine.ProfileMeta(
            id="meross.mss310",
            version=data["profile"]["version"],
            source="test",
            digest=None,
            requires_engine=None,
            data=data,
        )
        cls.compiled = profile_engine.compile_profile(meta)

    def dispatch(self, current, power, voltage):
        runtime = profile_engine.DeviceRuntime(
            "mss310-test", self.compiled)
        runtime.dispatch("Appliance.Control.Electricity", "GETACK", {
            "electricity": {
                "channel": 0,
                "config": {"electricityRatio": 100, "voltageRatio": 188},
                "current": current,
                "power": power,
                "voltage": voltage,
            },
        })
        return runtime

    def test_loaded_garland_measurements(self):
        runtime = self.dispatch(34, 3177, 2218)
        self.assertAlmostEqual(
            runtime.entities["voltage"].values["value"], 221.8)
        self.assertAlmostEqual(
            runtime.entities["current"].values["value"], 0.034)
        self.assertAlmostEqual(
            runtime.entities["power"].values["value"], 3.177)

    def test_unplugged_measurements(self):
        runtime = self.dispatch(0, 0, 2256)
        self.assertAlmostEqual(
            runtime.entities["voltage"].values["value"], 225.6)
        self.assertEqual(
            runtime.entities["current"].values["value"], 0)
        self.assertEqual(
            runtime.entities["power"].values["value"], 0)


if __name__ == "__main__":
    unittest.main()
