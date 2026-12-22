# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
"""Tests for the device profile linter.

Run with: python3 -m unittest test_profile_lint
"""

import json
import unittest
from pathlib import Path

from profile_lint import (
    DEFAULT_PROFILES,
    DEFAULT_SCHEMA,
    DEFAULT_SCHEMA_V4,
    expand_paths,
    lint_documents,
    load_documents,
    load_schema,
)


def profile(profile_id="test.device", entities=None, **overrides):
    data = {
        "schema_version": 2,
        "profile": {"id": profile_id, "version": "2026.12.0"},
        "match": {"type": ["test"]},
        "payloads": {
            "Appliance.Control.ToggleX": {
                "methods": ["GETACK", "PUSH"], "content": "control"},
        },
        "entities": entities or [{
            "key": "switch",
            "platform": "switch",
            "state": {
                "namespace": "Appliance.Control.ToggleX",
                "fields": {"onoff": "togglex[0].onoff"},
            },
        }],
    }
    data.update(overrides)
    return data


class ProfileLintTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_schema(DEFAULT_SCHEMA)
        cls.validator4 = load_schema(DEFAULT_SCHEMA_V4)

    def lint(self, *documents):
        return lint_documents(documents, self.validator)

    def test_bundled_profiles_are_clean(self):
        errors, warnings = lint_documents(
            load_documents(expand_paths([str(DEFAULT_PROFILES)])),
            self.validator, self.validator4)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_duplicate_entity_key_is_rejected(self):
        data = profile(entities=[
            {"key": "dup", "platform": "switch"},
            {"key": "dup", "platform": "switch"},
        ])
        errors, _ = self.lint(("a.yaml", data))
        self.assertTrue(any("duplicate entity key" in error for error in errors))

    def test_unknown_namespace_is_rejected(self):
        data = profile(entities=[{
            "key": "sensor",
            "platform": "sensor",
            "state": {"namespace": "Appliance.Unknown", "fields": {"value": "x"}},
        }])
        errors, _ = self.lint(("a.yaml", data))
        self.assertTrue(any("not declared in payloads" in error for error in errors))

    def test_duplicate_profile_id_is_rejected(self):
        errors, _ = self.lint(
            ("a.yaml", profile("test.same")),
            ("b.yaml", profile("test.same")),
        )
        self.assertTrue(any("duplicate profile id" in error for error in errors))

    def test_hub_with_subdevice_is_accepted(self):
        data = profile(
            "test.hub",
            match={"kind": "hub", "type": ["hub"]},
            subdevices=[{
                "match": {"type": ["sub"]},
                "entities": [{
                    "key": "temp",
                    "platform": "sensor",
                    "device": "subdevice",
                    "state": {
                        "namespace": "Appliance.Control.ToggleX",
                        "fields": {"value": "x"},
                    },
                }],
            }],
        )
        errors, _ = self.lint(("hub.yaml", data))
        self.assertEqual(errors, [])

    def test_subdevices_require_hub_kind(self):
        data = profile(
            "test.hub",
            subdevices=[{"match": {"type": ["sub"]}, "entities": [
                {"key": "temp", "platform": "sensor"}]}],
        )
        errors, _ = self.lint(("hub.yaml", data))
        self.assertTrue(any("match.kind hub" in error for error in errors))

    def test_unknown_core_field_is_rejected(self):
        data = profile()
        data["surprise"] = 1

        errors, _ = self.lint(("a.yaml", data))

        self.assertTrue(any("surprise" in error for error in errors))

    def test_extension_keys_are_accepted(self):
        data = profile()
        data["x-vendor"] = {"source": "capture"}
        data["match"]["x-note"] = "kept"
        data["entities"][0]["x-note"] = "kept"

        errors, warnings = self.lint(("a.yaml", data))

        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_unknown_platform_is_rejected(self):
        data = profile(entities=[{"key": "x", "platform": "toaster"}])

        errors, _ = self.lint(("a.yaml", data))

        self.assertTrue(errors)

    def test_unknown_method_is_rejected(self):
        data = profile(payloads={
            "Appliance.Control.ToggleX": {
                "methods": ["GETACK", "FUTURE"]},
        })

        errors, _ = self.lint(("a.yaml", data))

        self.assertTrue(errors)

    def test_climate_requires_capabilities(self):
        without = profile(entities=[{
            "key": "thermostat", "platform": "climate"}])
        with_caps = profile(entities=[{
            "key": "thermostat", "platform": "climate",
            "capabilities": {"hvac_modes": ["off", "heat"]}}])

        errors, _ = self.lint(("a.yaml", without))
        self.assertTrue(errors)
        errors, _ = self.lint(("b.yaml", with_caps))
        self.assertEqual(errors, [])

    def test_schema_versions_one_and_two_are_accepted(self):
        for version in (1, 2):
            data = profile()
            data["schema_version"] = version

            errors, _ = self.lint((f"v{version}.yaml", data))

            self.assertEqual(errors, [])

    def test_schema_v3_requires_content(self):
        data = profile()
        data["schema_version"] = 3
        data["payloads"]["Appliance.Control.ToggleX"].pop("content")

        errors, _ = self.lint(("v3.yaml", data))

        self.assertTrue(any("content" in error for error in errors))

    def test_schema_v3_accepts_classified_content(self):
        data = profile()
        data["schema_version"] = 3

        errors, _ = self.lint(("v3.yaml", data))

        self.assertEqual(errors, [])

    def test_unknown_content_is_rejected(self):
        data = profile()
        data["schema_version"] = 3
        data["payloads"]["Appliance.Control.ToggleX"]["content"] = "sensor"

        errors, _ = self.lint(("v3.yaml", data))

        self.assertTrue(any("content" in error for error in errors))

    def test_legacy_profile_without_content_warns(self):
        data = profile()
        data["schema_version"] = 2
        data["payloads"]["Appliance.Control.ToggleX"].pop("content")

        errors, warnings = self.lint(("v2.yaml", data))

        self.assertEqual(errors, [])
        self.assertTrue(any("required for schema v3" in warning
                            for warning in warnings))

    def test_bundled_profiles_use_schema_v3_or_v4(self):
        documents = load_documents(expand_paths([str(DEFAULT_PROFILES)]))
        self.assertTrue(all(data.get("schema_version") in (3, 4)
                            for _, data in documents))

    def test_energy_block_is_validated(self):
        data = profile()
        data["energy"] = {
            "source": "switch",
            "total": {"key": "energy_total"},
            "today": {"key": "energy_today", "name": "Today"},
            "hour": {"key": "energy_hour"},
        }

        errors, _ = self.lint(("energy.yaml", data))
        self.assertEqual(errors, [])

        data["energy"].pop("source")
        errors, _ = self.lint(("energy-invalid.yaml", data))
        self.assertTrue(any("source" in error for error in errors))

    def test_clock_policy_is_validated(self):
        data = profile()
        data["clock"] = {
            "enabled": False,
            "warn_after_s": 1,
            "sync_after_s": 4,
            "tolerance_samples": 2,
        }

        errors, _ = self.lint(("clock.yaml", data))
        self.assertEqual(errors, [])

        data["clock"]["tolerance_samples"] = 0
        errors, _ = self.lint(("clock-invalid.yaml", data))
        self.assertTrue(any("tolerance_samples" in error for error in errors))

    def test_schema_v3_subdevice_payload_requires_content(self):
        data = profile(
            "test.hub",
            match={"kind": "hub", "type": ["hub"]},
            subdevices=[{
                "match": {"type": ["sub"]},
                "payloads": {
                    "Appliance.Control.ToggleX": {
                        "methods": ["GETACK", "PUSH"]},
                },
                "entities": [{
                    "key": "switch",
                    "platform": "switch",
                    "device": "subdevice",
                }],
            }],
        )
        data["schema_version"] = 3

        errors, _ = self.lint(("v3-hub.yaml", data))

        self.assertTrue(any("content" in error for error in errors))

    def test_schema_copies_are_identical(self):
        docs_schema = Path(__file__).resolve().parents[4] / "docs" / \
            "device-profiles.schema.json"
        if not docs_schema.exists():
            self.skipTest("documentation schema not present")
        self.assertEqual(
            json.loads(docs_schema.read_text(encoding="utf-8")),
            json.loads(DEFAULT_SCHEMA.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()


class RequiresSchemaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_schema(DEFAULT_SCHEMA)

    def lint(self, *documents):
        return lint_documents(documents, self.validator)

    def test_requires_is_accepted_on_entities_namespaces_and_energy(self):
        data = profile(entities=[{
            "key": "power",
            "platform": "sensor",
            "requires": {"abilities": ["Appliance.Control.Electricity"]},
            "state": {
                "namespace": "Appliance.Control.ToggleX",
                "fields": {"value": "onoff"},
            },
        }])
        data["payloads"]["Appliance.Control.ToggleX"]["requires"] = {
            "abilities": ["Appliance.Control.Electricity"]}
        data["energy"] = {
            "requires": {"abilities": ["Appliance.Control.Electricity"]},
            "source": "power",
            "total": {"key": "energy_total"},
            "today": {"key": "energy_today"},
            "hour": {"key": "energy_hour"},
        }

        errors, _ = self.lint(("requires.yaml", data))

        self.assertEqual(errors, [])

    def test_requires_abilities_must_be_non_empty_strings(self):
        data = profile(entities=[{
            "key": "switch",
            "platform": "switch",
            "requires": {"abilities": []},
        }])

        errors, _ = self.lint(("requires-invalid.yaml", data))

        self.assertTrue(errors)

    def test_match_priority_must_be_an_integer(self):
        data = profile()
        data["match"]["priority"] = "high"

        errors, _ = self.lint(("priority-invalid.yaml", data))

        self.assertTrue(errors)


class BehaviorSchemaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_schema(DEFAULT_SCHEMA)

    def lint(self, *documents):
        return lint_documents(documents, self.validator)

    def test_behavior_is_accepted_with_requires_and_options(self):
        data = profile(behavior=[{
            "name": "test.module",
            "version": "1",
            "requires": {"abilities": ["Appliance.Control.ToggleX"]},
            "options": {"mode": "a"},
        }])

        errors, _ = self.lint(("behavior.yaml", data))

        self.assertEqual(errors, [])

    def test_behavior_requires_name_and_version(self):
        data = profile(behavior=[{"name": "test.module"}])

        errors, _ = self.lint(("behavior-invalid.yaml", data))

        self.assertTrue(errors)


class RequiresEngineRangeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_schema(DEFAULT_SCHEMA)

    def test_requires_engine_accepts_an_upper_bound(self):
        data = profile()
        data["profile"]["requires_engine"] = "<2.8"

        errors, _ = lint_documents([("range.yaml", data)], self.validator)

        self.assertEqual(errors, [])


class Schema4ProfileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_schema(DEFAULT_SCHEMA)
        cls.validator4 = load_schema(DEFAULT_SCHEMA_V4)

    def schema4_profile(self, **overrides):
        data = {
            "schema_version": 4,
            "profile": {
                "id": "test.schema4",
                "version": "2026.12.0",
                "requires_engine": ">=3.0",
            },
            "match": {"kind": "device", "type": ["test"]},
            "entities": [{
                "key": "switch",
                "platform": "switch",
                "channel": 0,
            }],
            "modules": [{
                "name": "meross.toggle",
                "version": "2",
                "options": {
                    "entity": "switch",
                    "capabilities": {
                        "onoff": {
                            "select": "meross.cap.onoff.togglex",
                        },
                    },
                },
            }],
        }
        data.update(overrides)
        return data

    def lint(self, *documents):
        return lint_documents(documents, self.validator, self.validator4)

    def test_schema4_valid_profile_is_accepted(self):
        errors, warnings = self.lint(("schema4.yaml", self.schema4_profile()))

        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_schema4_requires_engine_is_required(self):
        data = self.schema4_profile()
        data["profile"].pop("requires_engine")

        errors, _ = self.lint(("schema4.yaml", data))

        self.assertTrue(any("requires_engine" in error for error in errors))

    def test_schema4_requires_engine_must_be_at_least_3(self):
        data = self.schema4_profile()
        data["profile"]["requires_engine"] = ">=2.8"

        errors, _ = self.lint(("schema4.yaml", data))

        self.assertTrue(any("requires_engine >=3.0" in error
                            for error in errors))

    def test_schema4_duplicate_module_is_rejected(self):
        data = self.schema4_profile()
        data["modules"].append(dict(data["modules"][0]))

        errors, _ = self.lint(("schema4.yaml", data))

        self.assertTrue(any("duplicate module" in error for error in errors))

    def test_schema4_subdevices_require_hub_kind(self):
        data = self.schema4_profile()
        data["subdevices"] = [{
            "match": {"type": ["sub"]},
            "entities": [{"key": "temp", "platform": "sensor"}],
        }]

        errors, _ = self.lint(("schema4.yaml", data))

        self.assertTrue(any("match.kind hub" in error for error in errors))

    def test_schema4_without_validator_is_rejected(self):
        errors, _ = lint_documents(
            [("schema4.yaml", self.schema4_profile())], self.validator)

        self.assertTrue(any("validator is not configured" in error
                            for error in errors))


def test_default_schema_v4_is_available():
    from profile_lint import DEFAULT_SCHEMA_V4

    assert DEFAULT_SCHEMA_V4.is_file()


def test_schema4_profile_payload_cannot_own_capability_namespace():
    data = {
        "schema_version": 4,
        "profile": {"id": "test.overlap", "version": "2026.12.0",
                    "requires_engine": ">=3.3"},
        "match": {"type": ["mrs100"]},
        "payloads": {
            "Appliance.RollerShutter.Position": {
                "methods": ["GETACK", "PUSH"],
                "content": "control",
                "fields": {},
            },
        },
        "entities": [{"key": "position", "platform": "number",
                      "channel": 0}],
        "modules": [{"name": "meross.cover", "version": "3",
                     "options": {}}],
    }
    errors, _ = lint_documents(
        [("overlap.yaml", data)],
        load_schema(DEFAULT_SCHEMA), load_schema(DEFAULT_SCHEMA_V4))
    assert any("cannot be declared in profile payloads" in error
               for error in errors)


def test_schema4_documented_overlap_is_accepted():
    data = {
        "schema_version": 4,
        "profile": {"id": "test.overlap-ok", "version": "2026.12.0",
                    "requires_engine": ">=3.3"},
        "match": {"type": ["mrs100"]},
        "payloads": {
            "Appliance.RollerShutter.Position": {
                "x-allow-overlap": "Firmware reports a signed position",
                "methods": ["GETACK", "PUSH"],
                "content": "control",
                "fields": {"position": {"type": "integer"}},
            },
        },
        "entities": [{"key": "position", "platform": "number",
                      "channel": 0}],
        "modules": [{"name": "meross.cover", "version": "3",
                     "options": {}}],
    }
    errors, _ = lint_documents(
        [("overlap-ok.yaml", data)],
        load_schema(DEFAULT_SCHEMA), load_schema(DEFAULT_SCHEMA_V4))
    assert not any("x-allow-overlap" in error for error in errors)


def test_schema4_optional_module_key_is_validated():
    data = {
        "schema_version": 4,
        "profile": {"id": "test.optional", "version": "2026.12.0",
                    "requires_engine": ">=3.4.0"},
        "match": {"type": ["mss"]},
        "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
        "modules": [{
            "name": "meross.energy", "version": "3", "optional": True,
            "options": {"source": "power"},
        }],
    }
    errors, _ = lint_documents(
        [("optional.yaml", data)],
        load_schema(DEFAULT_SCHEMA), load_schema(DEFAULT_SCHEMA_V4))
    assert errors == []

    data["modules"][0]["optional"] = "yes"
    errors, _ = lint_documents(
        [("optional-bad.yaml", data)],
        load_schema(DEFAULT_SCHEMA), load_schema(DEFAULT_SCHEMA_V4))
    assert any("optional" in error or "boolean" in error for error in errors)

    data["modules"][0]["optional"] = True
    data["modules"][0]["surprise"] = True
    errors, _ = lint_documents(
        [("optional-unknown.yaml", data)],
        load_schema(DEFAULT_SCHEMA), load_schema(DEFAULT_SCHEMA_V4))
    assert any("surprise" in error or "additional" in error for error in errors)


class ProfileVersionFormatTest(unittest.TestCase):
    """profile.version must match the YYYY.MM.rev convention."""

    @classmethod
    def setUpClass(cls):
        cls.validator = load_schema(DEFAULT_SCHEMA)
        cls.validator4 = load_schema(DEFAULT_SCHEMA_V4)

    def lint(self, version):
        data = profile()
        data["profile"]["version"] = version
        return lint_documents(
            [("version.yaml", data)], self.validator, self.validator4)

    def test_valid_versions_are_accepted(self):
        for version in ("2026.12.0", "2026.12.1", "2027.01.0"):
            errors, _ = self.lint(version)
            self.assertEqual(errors, [], version)

    def test_invalid_versions_are_rejected_with_a_named_message(self):
        for version in ("1", "2026.12.18.1", "2027.1.0", "2026.1.0"):
            errors, _ = self.lint(version)
            self.assertTrue(
                any("test.device" in error and version in error
                    and "YYYY.MM.rev" in error for error in errors),
                (version, errors))

    def test_schema4_profile_version_is_checked(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.schema4", "version": "1",
                        "requires_engine": ">=3.0"},
            "match": {"kind": "device", "type": ["test"]},
            "entities": [{"key": "switch", "platform": "switch",
                          "channel": 0}],
            "modules": [{"name": "meross.toggle", "version": "2",
                         "options": {"entity": "switch"}}],
        }
        errors, _ = lint_documents(
            [("schema4-version.yaml", data)],
            self.validator, self.validator4)
        self.assertTrue(
            any("test.schema4" in error and "YYYY.MM.rev" in error
                for error in errors),
            errors)
