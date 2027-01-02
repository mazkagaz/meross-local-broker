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
                # Ability split (A2-full): the effective set is stored, the
                # unknown flag reflects abilities=None, and raw == effective
                # when the profile declares no ability exception.
                self.assertIsInstance(compiled.effective_abilities, tuple)
                self.assertEqual(compiled.abilities_unknown, abilities is None)
                if not (data.get("exceptions") or {}).get("abilities"):
                    self.assertEqual(
                        compiled.effective_abilities, compiled.abilities)

    def test_release_engine_version_is_installed(self):
        self.assertEqual(profile_engine.ENGINE_VERSION, "3.5.0")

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


class MssGenericV4sParityTest(unittest.TestCase):
    """Parity between the schema 3 family profile meross.mss and the
    schema 4 generic profile meross.mss.v4s (PROF-3).

    The unknown-abilities case (abilities=None) is excluded from this
    parity: schema 3 treats None as empty abilities (optional
    declarations omitted) while schema 4 treats None as unknown
    (optional module active). That case is covered by the engine 3.4.0
    tests and is not duplicated here.
    """

    def setUp(self):
        self.catalog = ProfileCatalog(str(PROFILES))

    def compile(self, profile_id, abilities):
        data = self.catalog.profiles[profile_id]
        return profile_engine.compile_profile(profile_engine.ProfileMeta(
            id=profile_id, version=data["profile"].get("version"),
            source="test", digest=None, requires_engine=None, data=data,
        ), abilities)

    def test_parity_with_electricity(self):
        abilities = {"Appliance.Control.ToggleX",
                     "Appliance.Control.Electricity"}
        v3 = self.compile("meross.mss", abilities)
        v4 = self.compile("meross.mss.v4s", abilities)

        self.assertEqual(v3.errors, [])
        self.assertEqual(v4.errors, [])
        # Same entities, same unique_ids: the silent-migration criterion.
        self.assertEqual(set(v3.entities), set(v4.entities))
        for key in sorted(set(v3.entities) & set(v4.entities)):
            self.assertEqual(v3.entities[key].uid, v4.entities[key].uid, key)
        self.assertEqual(
            set(v4.entities),
            {"switch", "power", "voltage", "current", "consumption",
             "energy_total", "energy_today", "energy_hour"})
        # Derived energy block present on both sides, same source.
        self.assertIsNotNone(v3.energy)
        self.assertIsNotNone(v4.energy)
        self.assertEqual(v3.energy.source, v4.energy.source)

        # Documented accepted gap (PROF-1 corrigendum, 2026-12-19): the
        # v3 meross.energy@1 behavior of meross.mss compiles the derived
        # entities with channel None while the v4 module compiles them at
        # the source channel (0). unique_ids are identical on both sides;
        # this gap is specific to meross.mss and never generalized.
        for key in ("energy_total", "energy_today", "energy_hour"):
            self.assertIsNone(v3.entities[key].channel)
            self.assertEqual(v4.entities[key].channel, 0)

    def test_parity_without_electricity(self):
        abilities = {"Appliance.Control.ToggleX"}
        v3 = self.compile("meross.mss", abilities)
        v4 = self.compile("meross.mss.v4s", abilities)

        self.assertEqual(v3.errors, [])
        self.assertEqual(v4.errors, [])
        # Optional module inactive: energy entities reserved, not
        # compiled; derived block absent. Same compiled surface as
        # schema 3.
        self.assertEqual(set(v3.entities), {"switch"})
        self.assertEqual(set(v4.entities), {"switch"})
        for key in sorted(set(v3.entities) & set(v4.entities)):
            self.assertEqual(v3.entities[key].uid, v4.entities[key].uid, key)
        self.assertIsNone(v3.energy)
        self.assertIsNone(v4.energy)
        self.assertNotIn("Appliance.Control.Electricity", v4.namespaces)

    def test_optional_module_follows_the_electricity_ability(self):
        active = self.compile("meross.mss.v4s", {
            "Appliance.Control.ToggleX",
            "Appliance.Control.Electricity",
        })
        inactive = self.compile("meross.mss.v4s", {
            "Appliance.Control.ToggleX",
        })

        self.assertIn("power", active.entities)
        self.assertIn("energy_total", active.entities)
        self.assertIsNotNone(active.energy)
        self.assertNotIn("power", inactive.entities)
        self.assertNotIn("energy_total", inactive.entities)
        self.assertIsNone(inactive.energy)

    def test_exact_and_legacy_profiles_are_unaffected(self):
        abilities = {"Appliance.Control.ToggleX",
                     "Appliance.Control.Electricity",
                     "Appliance.Control.Light"}
        expected = {
            "meross.mss110.v4s": {"switch"},
            "meross.mss305.v4s": {"switch", "power", "voltage", "current",
                                  "energy_total", "energy_today",
                                  "energy_hour"},
            "meross.mss310.v4s": {"switch", "power", "voltage", "current",
                                  "consumption", "energy_total",
                                  "energy_today", "energy_hour"},
            "meross.mss425f": {"outlet_1", "outlet_2", "outlet_3",
                               "outlet_4", "outlet_5", "outlet_6"},
            # meross.mss425 also matches the legacy msp844 type.
            "meross.mss425": {"outlet"},
            "meross.mss5": {"light"},
        }
        for profile_id, entity_keys in expected.items():
            with self.subTest(profile=profile_id):
                compiled = self.compile(profile_id, abilities)
                self.assertEqual(compiled.errors, [])
                self.assertEqual(set(compiled.entities), entity_keys)
