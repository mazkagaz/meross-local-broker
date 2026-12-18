# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
"""Tests for the shared device-to-profile matching."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import yaml

import profile_match
from profiles import ProfileCatalog

PROFILES = Path(__file__).with_name("device_profiles")


def device(uuid, device_type, abilities):
    return SimpleNamespace(
        uuid=uuid,
        device_type=device_type,
        sub_type=None,
        mac="AABBCCDDEEFF",
        child_subdevices=[],
        _abilities=abilities,
    )


def ability_getter(row):
    return lambda uuid: SimpleNamespace(ability_json=json.dumps(row))


class ProfileMatchTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.catalog = ProfileCatalog(str(PROFILES))


    def test_full_v4_then_schema3_fallback(self):
        unit = device("mss", "mss310",
                      {"Appliance.Control.ToggleX": {}})
        getter = ability_getter({"Appliance.Control.ToggleX": {}})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy(PROFILES / "schema.json", root / "schema.json")
            shutil.copy(PROFILES / "schema_v4.json", root / "schema_v4.json")
            shutil.copy(PROFILES / "mss310.yaml", root / "mss310.yaml")
            shutil.copy(PROFILES / "mss310_v4.yaml", root / "v4.yaml")
            full = profile_match.match_devices(
                ProfileCatalog(str(root)), [unit], getter)
            self.assertEqual(full["mss"]["id"], "meross.mss310.v4")
            (root / "v4.yaml").unlink()
            fallback = profile_match.match_devices(
                ProfileCatalog(str(root)), [unit], getter)
            self.assertEqual(fallback["mss"]["id"], "meross.mss310")

    def test_slim_profiles_win_for_activated_families(self):
        cases = (
            ("mss110", "meross.mss110.v4s",
             {"Appliance.Control.ToggleX": {}}),
            ("mss305", "meross.mss305.v4s",
             {"Appliance.Control.ToggleX": {},
              "Appliance.Control.Electricity": {}}),
            ("mss310", "meross.mss310.v4s",
             {"Appliance.Control.ToggleX": {},
              "Appliance.Control.Electricity": {}}),
            ("mts2", "meross.mts200.v4s",
             {"Appliance.Control.Thermostat.Mode": {}}),
            ("mts3", "meross.mts300.v4s",
             {"Appliance.Control.Thermostat.Mode": {}}),
            ("msg", "meross.garage.v4s",
             {"Appliance.GarageDoor.State": {}}),
            ("msh", "meross.msh300.v4s",
             {"Appliance.System.Online": {}}),
        )
        for index, (device_type, expected, abilities) in enumerate(cases):
            unit = device(f"d{index}", device_type, abilities)
            matches = profile_match.match_devices(
                self.catalog, [unit], ability_getter(abilities))
            self.assertEqual(matches[unit.uuid]["id"], expected, device_type)

    def test_msl610_v4_profile_wins_by_priority(self):
        bulb = device("bulb", "msl610", {
            "Appliance.Control.Light": {},
            "Appliance.Control.ToggleX": {},
        })
        matches = profile_match.match_devices(
            self.catalog, [bulb], ability_getter({
                "Appliance.Control.Light": {},
                "Appliance.Control.ToggleX": {},
            }))
        self.assertEqual(matches["bulb"]["id"], "meross.msl610.v4s")

    def test_matches_a_roller_shutter_from_its_abilities(self):
        roller = device("roller", "mrs100",
                        {"Appliance.RollerShutter.State": {}})
        matches = profile_match.match_devices(
            self.catalog, [roller], ability_getter({
                "Appliance.RollerShutter.State": {}}))
        info = matches["roller"]
        self.assertEqual(info["id"], "meross.mrs100.v4s")
        self.assertEqual(info["source"], "bundled")
        self.assertTrue(info["version"])

    def test_requires_the_declared_abilities(self):
        roller = device("roller", "mrs100", {})
        matches = profile_match.match_devices(
            self.catalog, [roller], ability_getter({}))
        self.assertIsNone(matches["roller"])

    def test_reports_an_override_source(self):
        overrides = Path(self.temporary.name) / "overrides"
        overrides.mkdir()
        source = PROFILES / "mrs100.yaml"
        data = yaml.safe_load(source.read_text())
        data["profile"]["version"] = "custom-1"
        (overrides / "mrs100.yaml").write_text(
            yaml.safe_dump(data, sort_keys=False))
        catalog = ProfileCatalog(str(PROFILES), str(overrides))

        roller = device("roller", "mrs100",
                        {"Appliance.RollerShutter.State": {}})
        matches = profile_match.match_devices(
            catalog, [roller], ability_getter({
                "Appliance.RollerShutter.State": {}}))
        info = matches["roller"]
        self.assertEqual(info["source"], "override")
        self.assertEqual(info["version"], "custom-1")


if __name__ == "__main__":
    unittest.main()


class MssOptionalMatchTest(unittest.TestCase):
    def setUp(self):
        self.catalog = ProfileCatalog(str(PROFILES))

    def test_optional_profile_wins_for_electricity_capable_mss(self):
        plug = device("mss620", "mss620", {
            "Appliance.Control.ToggleX": {},
            "Appliance.Control.Electricity": {},
        })
        matches = profile_match.match_devices(
            self.catalog, [plug], ability_getter({
                "Appliance.Control.ToggleX": {},
                "Appliance.Control.Electricity": {},
            }))
        self.assertEqual(matches["mss620"]["id"], "meross.mss.optional")

    def test_optional_profile_falls_back_without_electricity(self):
        plug = device("mss620", "mss620", {
            "Appliance.Control.ToggleX": {},
        })
        matches = profile_match.match_devices(
            self.catalog, [plug], ability_getter({
                "Appliance.Control.ToggleX": {},
            }))
        self.assertEqual(matches["mss620"]["id"], "meross.mss")

    def test_mss425f_exact_profile_wins_over_mss425(self):
        strip = device("strip", "mss425f",
                       {"Appliance.Control.ToggleX": {}})
        matches = profile_match.match_devices(
            self.catalog, [strip], ability_getter({
                "Appliance.Control.ToggleX": {},
            }))
        self.assertEqual(matches["strip"]["id"], "meross.mss425f")

    def test_exact_mss310_still_wins_over_optional_profile(self):
        plug = device("mss310", "mss310", {
            "Appliance.Control.ToggleX": {},
            "Appliance.Control.Electricity": {},
        })
        matches = profile_match.match_devices(
            self.catalog, [plug], ability_getter({
                "Appliance.Control.ToggleX": {},
                "Appliance.Control.Electricity": {},
            }))
        self.assertEqual(matches["mss310"]["id"], "meross.mss310.v4s")



class MatchPriorityTest(unittest.TestCase):
    def test_explicit_priority_breaks_a_same_prefix_tie(self):
        from profile_engine import MatchContext, ProfileMeta, match_candidates

        def entry(profile_id, priority):
            return ProfileMeta(
                id=profile_id,
                version="1",
                source="test",
                digest=None,
                requires_engine=None,
                data={"match": {"type": ["mss"], "priority": priority}},
            )

        result = match_candidates(
            [entry("mss", 0), entry("mss-optional", 10)],
            MatchContext(type="mss620", abilities=frozenset()),
        )

        self.assertEqual(result.profile.id, "mss-optional")
        self.assertFalse(result.ambiguous)

    def test_exact_type_still_wins_over_priority(self):
        from profile_engine import MatchContext, ProfileMeta, match_candidates

        def entry(profile_id, profile_type, priority=0):
            return ProfileMeta(
                id=profile_id,
                version="1",
                source="test",
                digest=None,
                requires_engine=None,
                data={"match": {"type": [profile_type], "priority": priority}},
            )

        result = match_candidates(
            [entry("mss-optional", "mss", 100), entry("mss310", "mss310")],
            MatchContext(type="mss310", abilities=frozenset()),
        )

        self.assertEqual(result.profile.id, "mss310")


class OverridePriorityTest(unittest.TestCase):
    def test_override_wins_over_bundled_priority(self):
        from profile_engine import MatchContext, ProfileMeta, match_candidates

        bundled = ProfileMeta(
            id="bundled", version="1", source="bundled", digest=None,
            requires_engine=None,
            data={"match": {"type": ["mss310"], "priority": 100}})
        override = ProfileMeta(
            id="override", version="1", source="override", digest=None,
            requires_engine=None,
            data={"match": {"type": ["mss310"]}})
        result = match_candidates(
            [bundled, override], MatchContext(
                type="mss310", abilities=frozenset()))
        self.assertEqual(result.profile.id, "override")
