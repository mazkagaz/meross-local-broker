"""Error-path tests for the vendored profile registry."""

import unittest

from profile_engine import ENGINE_VERSION, ProfileRegistry
from profile_engine.registry import engine_satisfies


def entry(profile_id="p", requires=None, version="1", name=None):
    profile = {"id": profile_id}
    if version is not None:
        profile["version"] = version
    if requires is not None:
        profile["requires_engine"] = requires
    data = {"schema_version": 2, "profile": profile}
    item = {"id": profile_id, "profile": data}
    if version is not None:
        item["version"] = version
    if name is not None:
        item["name"] = name
    return item


def catalog(*items, **overrides):
    payload = {
        "revision": "rev",
        "schema_version": 2,
        "profiles": list(items),
    }
    payload.update(overrides)
    return payload


class ProfileRegistryErrorTest(unittest.TestCase):
    def test_none_catalog_is_rejected_as_unsupported(self):
        registry = ProfileRegistry.from_catalog(None)
        self.assertEqual(registry.profiles, {})
        self.assertTrue(any("unsupported schema_version" in error
                            for error in registry.errors))

    def test_non_object_catalog_is_rejected(self):
        registry = ProfileRegistry.from_catalog([])
        self.assertIn("payload is not an object", registry.errors[0])

    def test_broker_errors_are_preserved_and_malformed_errors_are_reported(self):
        registry = ProfileRegistry.from_catalog(catalog(errors=["boom"]))
        self.assertEqual(registry.errors, ["boom"])

        registry = ProfileRegistry.from_catalog(
            catalog(errors={"unexpected": True}))
        self.assertTrue(any("malformed catalog errors" in error
                            for error in registry.errors))

    def test_unsupported_schema_is_rejected(self):
        for schema in (None, 3, True):
            with self.subTest(schema=schema):
                registry = ProfileRegistry.from_catalog(
                    catalog(**{"schema_version": schema}))
                self.assertEqual(registry.profiles, {})
                self.assertTrue(any("unsupported schema_version" in error
                                    for error in registry.errors))

    def test_malformed_profiles_and_entries_are_reported(self):
        registry = ProfileRegistry.from_catalog(
            catalog(profiles="not-a-list"))
        self.assertTrue(any("profiles is not a list" in error
                            for error in registry.errors))

        registry = ProfileRegistry.from_catalog(
            catalog("bad", {"id": "missing-profile"}, {"id": "p", "profile": []}))
        self.assertEqual(len(registry.errors), 3)

    def test_duplicate_and_incompatible_profiles_are_skipped(self):
        registry = ProfileRegistry.from_catalog(catalog(
            entry("same"), entry("same"),
            entry("future", requires=">=99.0"),
            entry("invalid", requires="not-a-version"),
        ))

        self.assertEqual(list(registry.profiles), ["same"])
        reasons = {item.id: item.reason for item in registry.skipped}
        self.assertEqual(reasons["same"], "duplicate profile id")
        self.assertIn("requires engine", reasons["future"])
        self.assertIn("requires engine", reasons["invalid"])

    def test_missing_version_is_skipped(self):
        registry = ProfileRegistry.from_catalog(catalog(
            entry("p", version=None)))
        self.assertEqual(registry.skipped[0].reason, "missing profile version")

    def test_summary_reports_loaded_skipped_and_registry_errors(self):
        registry = ProfileRegistry.from_catalog(catalog(
            entry("ok"), entry("future", requires=">=99.0"),
            errors=["catalog warning"]))
        summary = registry.summary()
        self.assertEqual(summary["profiles_loaded"], 1)
        self.assertEqual(summary["profiles_skipped"], 1)
        self.assertEqual(summary["registry_errors"], ["catalog warning"])
        self.assertEqual(summary["skipped_profiles"][0]["id"], "future")


class EngineRequirementTest(unittest.TestCase):
    def test_supported_operators(self):
        self.assertTrue(engine_satisfies(f">={ENGINE_VERSION}"))
        self.assertTrue(engine_satisfies(f"=={ENGINE_VERSION}"))
        self.assertTrue(engine_satisfies(f"<={ENGINE_VERSION}"))
        self.assertFalse(engine_satisfies(f">{ENGINE_VERSION}"))
        self.assertFalse(engine_satisfies(f"<{ENGINE_VERSION}"))

    def test_operator_defaults_to_greater_or_equal(self):
        self.assertTrue(engine_satisfies(ENGINE_VERSION))

    def test_invalid_or_empty_requirement_is_rejected(self):
        for requirement in ("", "not-a-version", ">=not-a-version",
                            "==1.0.0-extra"):
            with self.subTest(requirement=requirement):
                self.assertFalse(engine_satisfies(requirement))
