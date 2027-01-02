# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
"""Tests for the bundled device profile catalog.

Run with: python3 -m unittest test_profiles
"""

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import profile_engine
import profiles as profiles_module
from profiles import ProfileCatalog, diff_profiles

HERE = Path(__file__).parent
PROFILES = HERE / "device_profiles"


def minimal(profile_id, version="2026.12.0", **overrides):
    data = {
        "schema_version": 2,
        "profile": {"id": profile_id, "version": version},
        "match": {"type": ["test"]},
        "payloads": {
            "Appliance.Control.ToggleX": {"methods": ["GETACK"]},
        },
        "entities": [{
            "key": "state",
            "platform": "sensor",
            "state": {
                "namespace": "Appliance.Control.ToggleX",
                "fields": {"value": "onoff"},
            },
        }],
    }
    data.update(overrides)
    return data


class ProfileCatalogTest(unittest.TestCase):
    def setUp(self):
        patcher = patch("profiles.sign", return_value="test-signature")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_bundled_catalog_is_valid_and_stable(self):
        first = ProfileCatalog(str(PROFILES))
        second = ProfileCatalog(str(PROFILES))

        self.assertEqual(first.errors, [])
        self.assertEqual(len(first.profiles), 42)
        self.assertEqual(first.revision, second.revision)
        self.assertEqual(len(first.revision), 64)
        self.assertIn("meross.mrs100", first.profiles)

    def test_schema4_profile_is_loaded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy(PROFILES / "schema.json", root / "schema.json")
            shutil.copy(PROFILES / "schema_v4.json", root / "schema_v4.json")
            (root / "schema4.yaml").write_text("""
schema_version: 4
profile:
  id: test.schema4
  version: "2026.12.0"
  requires_engine: ">=3.0"
match:
  kind: device
  type: [test]
entities:
  - key: switch
    platform: switch
    channel: 0
modules:
  - name: meross.toggle
    version: "2"
    options:
      entity: switch
""", encoding="utf-8")

            catalog = ProfileCatalog(str(root), overrides_directory=str(root))

        self.assertEqual(catalog.errors, [])
        self.assertIn("test.schema4", catalog.profiles)
        self.assertEqual(catalog.profiles["test.schema4"]["schema_version"], 4)

    def test_schema4_optional_module_profile_is_loaded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy(PROFILES / "schema.json", root / "schema.json")
            shutil.copy(PROFILES / "schema_v4.json", root / "schema_v4.json")
            (root / "schema4_optional.yaml").write_text("""
schema_version: 4
profile:
  id: test.schema4.optional
  version: "2026.12.0"
  requires_engine: ">=3.4.0"
match:
  kind: device
  type: [test]
entities:
  - key: power
    platform: sensor
    channel: 0
modules:
  - name: meross.energy
    version: "3"
    optional: true
    options:
      source: power
""", encoding="utf-8")

            catalog = ProfileCatalog(str(root), overrides_directory=str(root))

        self.assertEqual(catalog.errors, [])
        self.assertIn("test.schema4.optional", catalog.profiles)

    def test_revision_payload_and_catalog_shape(self):
        catalog = ProfileCatalog(str(PROFILES))

        revision = catalog.revision_payload()
        self.assertEqual(revision["schema_version"], 2)
        self.assertEqual(revision["count"], 42)
        self.assertEqual(revision["errors"], 0)

        payload = catalog.payload()
        self.assertEqual(payload["revision"], catalog.revision)
        self.assertEqual(payload["engine"]["version"], profile_engine.ENGINE_VERSION)
        self.assertEqual(
            len(payload["engine"]["module_registry"]), 64)
        self.assertEqual(
            [item["name"] for item in payload["engine"]["modules"]],
            ["meross.cover", "meross.cover", "meross.energy",
             "meross.energy", "meross.garage", "meross.garage",
             "meross.hub", "meross.hub", "meross.light", "meross.light",
             "meross.thermostat", "meross.thermostat",
             "meross.toggle", "meross.toggle"])
        self.assertEqual(
            [item["name"] for item in payload["engine"]["capabilities"]],
            ["meross.cap.cover.config", "meross.cap.cover.config",
             "meross.cap.cover.rollershutter", "meross.cap.cover.rollershutter",
             "meross.cap.energy.consumptionh",
             "meross.cap.energy.consumptionh",
             "meross.cap.energy.consumptionx",
             "meross.cap.energy.consumptionx",
             "meross.cap.energy.electricity",
             "meross.cap.energy.electricity",
             "meross.cap.energy.electricityx",
             "meross.cap.energy.electricityx",
             "meross.cap.garage.config", "meross.cap.garage.config",
             "meross.cap.garage.door", "meross.cap.garage.door",
             "meross.cap.hub.online", "meross.cap.hub.online",
             "meross.cap.light.backlight", "meross.cap.light.backlight",
             "meross.cap.light.light", "meross.cap.light.light",
             "meross.cap.onoff.togglex", "meross.cap.onoff.togglex",
             "meross.cap.thermostat.mode", "meross.cap.thermostat.mode",
             "meross.cap.thermostat.schedule",
             "meross.cap.thermostat.schedule"])
        ids = sorted(item["id"] for item in payload["profiles"])
        self.assertEqual(ids, [
            "meross.em", "meross.garage", "meross.garage.v4", "meross.garage.v4s", "meross.hp110",
            "meross.map100", "meross.mfc", "meross.mod", "meross.mrs", "meross.mrs100",
            "meross.mrs100.v4", "meross.mrs100.v4s", "meross.ms600", "meross.msh300",
            "meross.msh300.v4", "meross.msh300.v4s", "meross.msl", "meross.msl120",
            "meross.msl610", "meross.msl610.v4", "meross.msl610.v4s", "meross.mss",
            "meross.mss.optional", "meross.mss.v4s", "meross.mss110.v4", "meross.mss110.v4s", "meross.mss305",
            "meross.mss305.v4", "meross.mss305.v4s", "meross.mss310", "meross.mss310.v4",
            "meross.mss310.v4s", "meross.mss425", "meross.mss425f", "meross.mss5", "meross.msxh0", "meross.mts200",
            "meross.mts200.v4", "meross.mts200.v4s", "meross.mts300", "meross.mts300.v4",
            "meross.mts300.v4s",
        ])
        for item in payload["profiles"]:
            self.assertEqual(item["source"], "bundled")
            self.assertEqual(len(item["hash"]), 64)
            self.assertIn("profile", item)


    def test_mss_optional_profile_contract(self):
        catalog = ProfileCatalog(str(PROFILES))
        data = catalog.profiles["meross.mss.optional"]

        self.assertEqual(data["profile"]["requires_engine"], "<2.8")
        self.assertEqual(data["match"]["priority"], 10)
        self.assertEqual(data["match"]["type"][0], "mss")
        self.assertIn(
            "Appliance.Control.Electricity",
            data["match"]["abilities"]["all"])
        self.assertTrue(any(
            entity.get("requires", {}).get("abilities") == [
                "Appliance.Control.Electricity"]
            for entity in data["entities"]))
        self.assertEqual(
            data["payloads"]["Appliance.Control.Electricity"]["requires"],
            {"abilities": ["Appliance.Control.Electricity"]})

    def test_msl610_profile_matches_light_and_togglex(self):
        catalog = ProfileCatalog(str(PROFILES))
        data = catalog.profiles["meross.msl610"]
        meta = profile_engine.ProfileMeta(
            id="meross.msl610",
            version=data["profile"]["version"],
            source="test",
            digest=None,
            requires_engine=None,
            data=data,
        )
        result = profile_engine.match_candidates(
            [meta],
            profile_engine.MatchContext(
                type="msl610",
                abilities=frozenset({
                    "Appliance.Control.Light",
                    "Appliance.Control.ToggleX",
                }),
            ),
        )
        self.assertEqual(result.profile.id, "meross.msl610")
        compiled = profile_engine.compile_profile(meta)
        self.assertEqual(compiled.errors, [])
        runtime = profile_engine.DeviceRuntime("msl610-test", compiled)
        self.assertEqual(runtime.dispatch(
            "Appliance.Control.ToggleX", "PUSH",
            {"togglex": [{"channel": 0, "onoff": 1, "lmTime": 1}]}), 1)
        self.assertEqual(runtime.dispatch(
            "Appliance.Control.Light", "PUSH",
            {"light": {"capacity": 6, "channel": 0,
                       "temperature": 50, "luminance": 20}}), 2)
        values = runtime.entities["light"].values
        self.assertEqual(values["onoff"], 1)
        self.assertEqual(values["brightness"], 20)
        self.assertEqual(values["color_temp"], 50)
        command = compiled.entities["light"].commands["set_color_temp"]
        self.assertEqual(command.namespace, "Appliance.Control.Light")
        self.assertEqual(command.payload["light"]["capacity"], 6)
        self.assertEqual(command.payload["light"]["temperature"], "$value")
        self.assertEqual(command.payload["light"]["luminance"],
                         "$brightness")
        brightness = compiled.entities["light"].commands["set_brightness"]
        self.assertEqual(brightness.payload["light"]["capacity"], 4)
        self.assertEqual(brightness.payload["light"]["luminance"], "$value")

    def test_mss_profiles_do_not_poll_togglex(self):
        catalog = ProfileCatalog(str(PROFILES))
        for profile_id in ("meross.mss", "meross.mss310", "meross.mss425f"):
            methods = catalog.profiles[profile_id]["payloads"][
                "Appliance.Control.ToggleX"]["methods"]
            self.assertIn("PUSH", methods)
            self.assertNotIn("GET", methods)
            self.assertNotIn("GETACK", methods)

    def test_mss110_matches_the_generic_mss_profile(self):
        catalog = ProfileCatalog(str(PROFILES))
        meta = profile_engine.ProfileMeta(
            id="meross.mss",
            version=catalog.profiles["meross.mss"]["profile"]["version"],
            source="test",
            digest=None,
            requires_engine=None,
            data=catalog.profiles["meross.mss"],
        )
        result = profile_engine.match_candidates(
            [meta],
            profile_engine.MatchContext(
                type="mss110",
                abilities=frozenset({"Appliance.Control.ToggleX"}),
            ),
        )
        self.assertEqual(result.profile.id, "meross.mss")

    def test_mss_toggle_commands_use_an_object(self):
        catalog = ProfileCatalog(str(PROFILES))
        for profile_id in ("meross.mss", "meross.mss310"):
            entity = next(
                item for item in catalog.profiles[profile_id]["entities"]
                if item["key"] == "switch")
            for command in ("turn_on", "turn_off"):
                payload = entity["commands"][command]["payload"]
                self.assertIsInstance(payload["togglex"], dict)

    def test_mss425f_profile_contract(self):
        catalog = ProfileCatalog(str(PROFILES))
        data = catalog.profiles["meross.mss425f"]

        self.assertEqual(data["profile"]["version"], "2026.12.0")
        self.assertEqual(data["match"]["type"], ["mss425f"])
        self.assertEqual(data["match"]["abilities"]["all"],
                         ["Appliance.Control.ToggleX"])
        togglex = data["payloads"]["Appliance.Control.ToggleX"]
        self.assertEqual(togglex["methods"], ["SET", "SETACK", "PUSH"])
        self.assertNotIn("GET", togglex["methods"])
        self.assertNotIn("GETACK", togglex["methods"])
        expected = [
            ("outlet_1", 0, "Master"),
            ("outlet_2", 1, "Outlet 1"),
            ("outlet_3", 2, "Outlet 2"),
            ("outlet_4", 3, "Outlet 3"),
            ("outlet_5", 4, "Outlet 4"),
            ("outlet_6", 5, "USB"),
        ]
        self.assertEqual(
            [(item["key"], item["channel"], item["name"])
             for item in data["entities"]],
            expected)
        for entity in data["entities"]:
            self.assertEqual(entity["platform"], "switch")
            for command, onoff in (("turn_on", 1), ("turn_off", 0)):
                payload = entity["commands"][command]["payload"]
                self.assertEqual(payload, {
                    "togglex": {"channel": "$channel", "onoff": onoff}})
                self.assertNotIn("channel", payload)
                self.assertIsInstance(payload["togglex"], dict)

    def test_mss425f_exact_profile_wins_over_mss425_prefix(self):
        catalog = ProfileCatalog(str(PROFILES))
        metas = []
        for profile_id in ("meross.mss425", "meross.mss425f"):
            data = catalog.profiles[profile_id]
            metas.append(profile_engine.ProfileMeta(
                id=profile_id,
                version=data["profile"]["version"],
                source="test",
                digest=None,
                requires_engine=None,
                data=data,
            ))
        result = profile_engine.match_candidates(
            metas,
            profile_engine.MatchContext(
                type="mss425f",
                abilities=frozenset({"Appliance.Control.ToggleX"}),
            ),
        )
        self.assertEqual(result.profile.id, "meross.mss425f")

    def test_mss310_measurement_scales_units_and_energy_entity(self):
        catalog = ProfileCatalog(str(PROFILES))
        self.assertEqual(
            catalog.profiles["meross.mss310"]["profile"]["requires_engine"],
            ">=2.6")
        fields = catalog.profiles["meross.mss310"]["payloads"][
            "Appliance.Control.Electricity"]["fields"]["electricity"]["fields"]
        self.assertEqual(fields["voltage"]["scale"], 0.1)
        self.assertEqual(fields["current"]["scale"], 0.001)
        self.assertEqual(fields["power"]["scale"], 0.001)
        self.assertEqual(fields["voltage"]["unit"], "V")
        self.assertEqual(fields["current"]["unit"], "A")
        self.assertEqual(fields["power"]["unit"], "W")
        energy = next(
            item for item in catalog.profiles["meross.mss310"]["entities"]
            if item["key"] == "consumption")
        self.assertEqual(energy["unit"], "kWh")
        self.assertEqual(energy["device_class"], "energy")

    def test_invalid_profile_is_excluded_without_breaking_catalog(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            shutil.copy(PROFILES / "schema.json", directory / "schema.json")
            shutil.copy(PROFILES / "mss310.yaml", directory / "mss310.yaml")
            (directory / "broken.yaml").write_text(
                json.dumps({"schema_version": 1}), encoding="utf-8")

            catalog = ProfileCatalog(str(directory))

        self.assertEqual(list(catalog.profiles), ["meross.mss310"])
        self.assertEqual(len(catalog.errors), 1)
        self.assertEqual(catalog.errors[0]["file"], "bundled:broken.yaml")

    def test_extension_keys_survive_and_unknown_core_fields_are_rejected(self):
        entity = {
            "key": "state",
            "platform": "sensor",
            "state": {
                "namespace": "Appliance.Control.ToggleX",
                "fields": {"value": "onoff"},
            },
        }
        good = {
            "schema_version": 2,
            "profile": {"id": "test.good", "version": "2026.12.0"},
            "match": {"type": ["test"]},
            "payloads": {
                "Appliance.Control.ToggleX": {"methods": ["GETACK"]},
            },
            "entities": [entity],
            "x-vendor": {"source": "capture"},
        }
        bad = {
            "schema_version": 2,
            "profile": {"id": "test.bad", "version": "2026.12.0"},
            "match": {"type": ["test"]},
            "payloads": {
                "Appliance.Control.ToggleX": {"methods": ["GETACK"]},
            },
            "entities": [entity],
            "surprise": 1,
        }
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            shutil.copy(PROFILES / "schema.json", directory / "schema.json")
            (directory / "good.yaml").write_text(
                json.dumps(good), encoding="utf-8")
            (directory / "bad.yaml").write_text(
                json.dumps(bad), encoding="utf-8")

            catalog = ProfileCatalog(str(directory))
            payload = catalog.payload()

        self.assertEqual(list(catalog.profiles), ["test.good"])
        self.assertEqual([error["file"] for error in catalog.errors],
                         ["bundled:bad.yaml"])
        served = next(item for item in payload["profiles"]
                      if item["id"] == "test.good")
        self.assertEqual(served["profile"]["x-vendor"],
                         {"source": "capture"})


class ProfileOverrideTest(unittest.TestCase):
    def setUp(self):
        patcher = patch("profiles.sign", return_value="test-signature")
        patcher.start()
        self.addCleanup(patcher.stop)

    def prepare(self, bundled, overrides):
        base = bundled / "schema.json"
        shutil.copy(PROFILES / "schema.json", base)
        for name, data in overrides.items():
            (bundled / name).write_text(json.dumps(data), encoding="utf-8")
        (bundled / "base.yaml").write_text(
            json.dumps(minimal("test.base")), encoding="utf-8")

    def test_override_replaces_bundled_profile(self):
        with tempfile.TemporaryDirectory() as bundled_tmp, \
                tempfile.TemporaryDirectory() as override_tmp:
            bundled, overrides = Path(bundled_tmp), Path(override_tmp)
            self.prepare(bundled, {})
            (overrides / "base.yaml").write_text(
                json.dumps(minimal("test.base", version="2026.12.1")),
                encoding="utf-8")

            catalog = ProfileCatalog(str(bundled), str(overrides))

        self.assertEqual(catalog.errors, [])
        self.assertEqual(catalog.profiles["test.base"]["profile"]["version"],
                         "2026.12.1")
        self.assertEqual(catalog.sources["test.base"], "override")
        served = catalog.payload()["profiles"][0]
        self.assertEqual(served["source"], "override")

    def test_invalid_override_keeps_the_bundled_profile(self):
        with tempfile.TemporaryDirectory() as bundled_tmp, \
                tempfile.TemporaryDirectory() as override_tmp:
            bundled, overrides = Path(bundled_tmp), Path(override_tmp)
            self.prepare(bundled, {})
            (overrides / "broken.yaml").write_text(
                json.dumps({**minimal("test.base", version="2026.12.1"),
                            "surprise": 1}), encoding="utf-8")

            catalog = ProfileCatalog(str(bundled), str(overrides))

        self.assertEqual(catalog.profiles["test.base"]["profile"]["version"],
                         "2026.12.0")
        self.assertEqual(catalog.sources["test.base"], "bundled")
        self.assertEqual(len(catalog.errors), 1)
        self.assertTrue(catalog.errors[0]["file"].startswith("override:"))

    def test_override_can_add_a_new_profile(self):
        with tempfile.TemporaryDirectory() as bundled_tmp, \
                tempfile.TemporaryDirectory() as override_tmp:
            bundled, overrides = Path(bundled_tmp), Path(override_tmp)
            self.prepare(bundled, {})
            (overrides / "extra.yaml").write_text(
                json.dumps(minimal("test.extra")), encoding="utf-8")

            catalog = ProfileCatalog(str(bundled), str(overrides))

        self.assertEqual(sorted(catalog.profiles),
                         ["test.base", "test.extra"])
        self.assertEqual(catalog.sources["test.extra"], "override")

    def test_override_revision_differs(self):
        with tempfile.TemporaryDirectory() as bundled_tmp, \
                tempfile.TemporaryDirectory() as override_tmp:
            bundled, overrides = Path(bundled_tmp), Path(override_tmp)
            self.prepare(bundled, {})
            plain = ProfileCatalog(str(bundled), "")
            (overrides / "base.yaml").write_text(
                json.dumps(minimal("test.base", version="2026.12.1")),
                encoding="utf-8")
            overridden = ProfileCatalog(str(bundled), str(overrides))

        self.assertNotEqual(plain.revision, overridden.revision)

    def test_duplicate_override_is_rejected(self):
        with tempfile.TemporaryDirectory() as bundled_tmp, \
                tempfile.TemporaryDirectory() as override_tmp:
            bundled, overrides = Path(bundled_tmp), Path(override_tmp)
            self.prepare(bundled, {})
            (overrides / "a.yaml").write_text(
                json.dumps(minimal("test.base", version="2026.12.1")),
                encoding="utf-8")
            (overrides / "b.yaml").write_text(
                json.dumps(minimal("test.base", version="2026.12.2")),
                encoding="utf-8")

            catalog = ProfileCatalog(str(bundled), str(overrides))

        self.assertEqual(len(catalog.errors), 1)
        self.assertIn("duplicate profile id", catalog.errors[0]["error"])

    def test_dropping_an_override_reloads_on_next_access(self):
        with tempfile.TemporaryDirectory() as bundled_tmp, \
                tempfile.TemporaryDirectory() as override_tmp:
            bundled, overrides = Path(bundled_tmp), Path(override_tmp)
            self.prepare(bundled, {})
            profiles_module._catalog = None
            profiles_module._override_signature = ()
            try:
                with patch.object(
                        profiles_module, "_DEFAULT_DIR", str(bundled)), \
                        patch.object(
                            profiles_module, "_DEFAULT_OVERRIDES",
                            str(overrides)):
                    first = profiles_module.get_catalog()
                    (overrides / "base.yaml").write_text(
                        json.dumps({**minimal("test.base", version="2026.12.1"),
                                    "x-note": "changed"}),
                        encoding="utf-8")
                    second = profiles_module.get_catalog()
            finally:
                profiles_module._catalog = None
                profiles_module._override_signature = ()

        self.assertNotEqual(first.revision, second.revision)
        self.assertEqual(second.sources["test.base"], "override")

    def test_diff_reports_added_removed_and_changed(self):
        diff = diff_profiles(
            {"a": "1", "b": "2", "c": "3"},
            {"a": "1", "b": "9", "d": "4"})

        self.assertEqual(diff, {
            "added": ["d"], "removed": ["c"], "changed": ["b"]})


if __name__ == "__main__":
    unittest.main()


def test_schema4_payload_exposes_documented_overlap():
    schema = json.loads((PROFILES / "schema_v4.json").read_text(
        encoding="utf-8"))
    properties = schema["$defs"]["payload"]["properties"]
    assert properties["x-allow-overlap"]["type"] == "string"


def test_engine_manifest_version_matches_engine_version():
    manifest = json.loads(
        (HERE / "engine_manifest.json").read_text(encoding="utf-8"))
    assert profile_engine.ENGINE_VERSION == "3.5.0"
    assert manifest["engine"] == "3.5.0"
    assert manifest["version"] == "3.5.0"
    assert manifest["engine"] == profile_engine.ENGINE_VERSION
    assert manifest["version"] == profile_engine.ENGINE_VERSION


def test_engine_manifest_exposes_m3_2_modules_and_capabilities():
    manifest = json.loads(
        (HERE / "engine_manifest.json").read_text(encoding="utf-8"))
    modules = {(item["name"], item["version"])
               for item in manifest["modules"]}
    assert ("meross.cover", "3") in modules
    assert ("meross.light", "3") in modules
    capabilities = {(item["name"], item["version"])
                    for item in manifest["capabilities"]}
    assert ("meross.cap.onoff.togglex", "2.0.0") in capabilities
    modules_by_name = {item["name"]: item for item in manifest["modules"]}
    for module in modules_by_name.values():
        for entity in module["provides"]["entities"]:
            assert set(("key", "platform", "defaults")) <= set(entity)
    for module in manifest["modules"]:
        assert isinstance(module["quirks"], list)
    for entry in manifest["capabilities"]:
        assert entry["kind"] == "capability"
        assert entry["contract"]["version"] == entry["version"]
    for entry in manifest["modules"] + manifest["capabilities"]:
        published = dict(entry)
        expected = published.pop("contract_hash")
        body = json.dumps(
            published, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False).encode("utf-8")
        assert hashlib.sha256(body).hexdigest() == expected


def test_catalog_variant_matrix_has_slim_full_and_schema3():
    catalog = ProfileCatalog(str(PROFILES))
    families = (
        ("mss", "mss110.v4", "mss110.v4s"),
        ("mss305", "mss305.v4", "mss305.v4s"),
        ("mss310", "mss310.v4", "mss310.v4s"),
        ("mts200", "mts200.v4", "mts200.v4s"),
        ("mts300", "mts300.v4", "mts300.v4s"),
        ("garage", "garage.v4", "garage.v4s"),
        ("msh300", "msh300.v4", "msh300.v4s"),
        ("mrs100", "mrs100.v4", "mrs100.v4s"),
        ("msl610", "msl610.v4", "msl610.v4s"),
    )
    for schema3, full, slim in families:
        ids = {f"meross.{item}" for item in (schema3, full, slim)}
        assert ids <= set(catalog.profiles), ids
        priorities = [
            catalog.profiles[f"meross.{item}"]["match"].get("priority", 0)
            for item in (schema3, full, slim)
        ]
        assert priorities[2] > priorities[1] >= priorities[0], ids
