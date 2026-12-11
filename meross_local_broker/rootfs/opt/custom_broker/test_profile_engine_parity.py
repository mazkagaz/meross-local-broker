# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
"""Parity checks for the shared profile engine vendored from the
integration."""
from __future__ import annotations

import os
import unittest
from pathlib import Path

import profile_engine
from profiles import ProfileCatalog

PROFILES = Path(__file__).with_name("device_profiles")
FILES = (
    "compiler.py",
    "constants.py",
    "match.py",
    "models.py",
    "modules.py",
    "paths.py",
    "registry.py",
    "runtime.py",
)


class SharedProfileEngineTest(unittest.TestCase):
    def test_every_bundled_profile_compiles(self):
        catalog = ProfileCatalog(str(PROFILES))
        self.assertEqual(catalog.errors, [])
        self.assertTrue(catalog.profiles)

        for profile_id, data in catalog.profiles.items():
            with self.subTest(profile=profile_id):
                profile = profile_engine.ProfileMeta(
                    id=profile_id,
                    version=data["profile"].get("version"),
                    source="test",
                    digest=None,
                    requires_engine=None,
                    data=data,
                )
                abilities = None
                if data.get("schema_version") == 4:
                    match = data.get("match") or {}
                    abilities = set(
                        (match.get("abilities") or {}).get("all") or [])
                    abilities.update((data.get("payloads") or {}).keys())
                    for item in profile_engine.DEFAULT_CAPABILITIES.manifest():
                        abilities.update(
                            (item.get("requires") or {}).get(
                                "abilities", {}).get("all", []))
                compiled = profile_engine.compile_profile(profile, abilities)
                self.assertEqual(compiled.errors, [])
                self.assertTrue(
                    compiled.entities or compiled.subdevices,
                    f"{profile_id} exposes no entity or template")

    def test_release_engine_version_is_installed(self):
        self.assertEqual(profile_engine.ENGINE_VERSION, "3.3.0")

    def test_content_policy_is_compiled(self):
        data = ProfileCatalog(str(PROFILES)).profiles["meross.mss310"]
        compiled = profile_engine.compile_profile(profile_engine.ProfileMeta(
            id="meross.mss310", version="test", source="test",
            digest=None, requires_engine=None, data=data,
        ))

        electricity = compiled.namespaces["Appliance.Control.Electricity"]
        self.assertEqual(electricity.content, "sensor_fast")
        self.assertEqual(electricity.polling.strategy, "smart")
        self.assertEqual(electricity.polling.period_s, 5)
        self.assertFalse(electricity.polling.push)

        toggle = compiled.namespaces["Appliance.Control.ToggleX"]
        self.assertEqual(toggle.content, "control")
        self.assertEqual(toggle.polling.strategy, "default")
        self.assertTrue(toggle.polling.push)

    def test_energy_block_compiles_generic_outputs(self):
        data = {
            "schema_version": 3,
            "profile": {"id": "test.energy", "version": "1"},
            "match": {"type": ["mss310"]},
            "payloads": {
                "Appliance.Control.Electricity": {
                    "methods": ["GETACK", "PUSH"],
                    "content": "sensor_fast",
                    "fields": {},
                },
            },
            "entities": [{
                "key": "power", "platform": "sensor", "channel": 0,
                "state": {
                    "namespace": "Appliance.Control.Electricity",
                    "fields": {"value": "power"},
                },
            }],
            "energy": {
                "source": "power",
                "total": {"key": "energy_total"},
                "today": {"key": "energy_today"},
                "hour": {"key": "energy_hour"},
            },
        }
        compiled = profile_engine.compile_profile(profile_engine.ProfileMeta(
            id="test.energy", version="1", source="test", digest=None,
            requires_engine=None, data=data,
        ))

        self.assertIsNotNone(compiled.energy)
        self.assertEqual(compiled.energy.source, "power")
        self.assertEqual(
            {compiled.entities[key].unit for key in (
                "energy_total", "energy_today", "energy_hour")},
            {"kWh"})

    def test_runtime_golden_frames(self):
        profile = profile_engine.ProfileMeta(
            id="meross.mrs100",
            version="test",
            source="test",
            digest=None,
            requires_engine=None,
            data=ProfileCatalog(str(PROFILES)).profiles["meross.mrs100"],
        )
        compiled = profile_engine.compile_profile(profile)
        runtime = profile_engine.DeviceRuntime("u1", compiled)

        self.assertEqual(runtime.dispatch(
            "Appliance.RollerShutter.Position", "PUSH",
            {"position": [{"channel": 0, "position": 42}]}), 2)
        self.assertEqual(
            runtime.entities["cover"].values["position"], 42)
        self.assertEqual(
            runtime.entities["position"].values["value"], 42)
        self.assertEqual(compiled.entities["open_duration"].mode, "box")
        self.assertEqual(compiled.entities["close_duration"].mode, "box")
        self.assertEqual(compiled.entities["position"].mode, "slider")

        self.assertEqual(runtime.dispatch(
            "Appliance.RollerShutter.Adjust", "PUSH",
            {"adjust": [{"channel": 0, "status": 2}]}), 0)
        self.assertNotIn("calibration_status", runtime.entities)

        self.assertEqual(runtime.dispatch(
            "Appliance.RollerShutter.State", "PUSH",
            {"state": [{"channel": 0, "state": 2,
                        "timestamp": 1795356738}]}), 1)
        self.assertEqual(
            runtime.entities["cover"].values["movement"], 2)

    def test_vendored_modules_match_the_integration(self):
        source_root = os.environ.get("MEROSS_CLOUD_REPO")
        if not source_root:
            self.skipTest("MEROSS_CLOUD_REPO is not set")
        source = (Path(source_root) / "custom_components/meross_local_cloud"
                  / "profiles")
        vendored = Path(profile_engine.__file__).with_name(
            "compiler.py").parent
        self.assertTrue(source.is_dir(), f"missing source {source}")
        for name in FILES:
            with self.subTest(file=name):
                self.assertEqual(
                    (source / name).read_bytes(),
                    (vendored / name).read_bytes())


if __name__ == "__main__":
    unittest.main()


class MssOptionalCompilationTest(unittest.TestCase):
    def setUp(self):
        self.data = ProfileCatalog(str(PROFILES)).profiles["meross.mss.optional"]

    def compile(self, abilities):
        return profile_engine.compile_profile(profile_engine.ProfileMeta(
            id="meross.mss.optional", version="test", source="test",
            digest=None, requires_engine=None, data=self.data,
        ), abilities)

    def test_optional_electricity_is_absent_without_its_ability(self):
        compiled = self.compile({"Appliance.Control.ToggleX"})

        self.assertEqual(set(compiled.entities), {"switch"})
        self.assertNotIn(
            "Appliance.Control.Electricity", compiled.namespaces)
        self.assertIsNone(compiled.energy)

    def test_optional_electricity_is_present_with_its_ability(self):
        compiled = self.compile({
            "Appliance.Control.ToggleX",
            "Appliance.Control.Electricity",
        })

        self.assertIn("power", compiled.entities)
        self.assertIn("voltage", compiled.entities)
        self.assertIn("current", compiled.entities)
        self.assertIn("consumption", compiled.entities)
        self.assertIn("energy_total", compiled.entities)
        self.assertIn("Appliance.Control.Electricity", compiled.namespaces)
        self.assertIsNotNone(compiled.energy)
