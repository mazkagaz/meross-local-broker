#!/usr/bin/env python3
"""Functional check for the schema 4 pilot compiler.

Runs outside the unit suite and inside the Docker E2E environment, so the
shared engine is exercised with the same Python/dependency set as the broker.
"""
from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CUSTOM = ROOT / "meross_local_broker" / "rootfs" / "opt" / "custom_broker"
sys.path.insert(0, str(CUSTOM))

from profile_engine import ProfileMeta, compile_profile  # noqa: E402
from profile_engine import build_engine_manifest  # noqa: E402


class Schema4EngineTest(unittest.TestCase):
    def test_pilot_profile_compiles(self):
        data = {
            "schema_version": 4,
            "profile": {
                "id": "meross.schema4.pilot",
                "version": "1",
                "requires_engine": ">=3.0",
            },
            "match": {"kind": "device", "type": ["mss310"]},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{
                "name": "meross.toggle",
                "version": "2",
                "options": {"entity": "switch"},
            }],
        }
        profile = ProfileMeta(
            id="meross.schema4.pilot",
            version="1",
            source="test",
            digest=None,
            requires_engine=">=3.0",
            data=data,
        )

        compiled = compile_profile(profile, ["Appliance.Control.ToggleX"])

        self.assertEqual(compiled.errors, [])
        entity = compiled.entities["switch"]
        self.assertEqual(entity.state.namespace, "Appliance.Control.ToggleX")
        self.assertEqual(
            entity.commands["turn_on"].payload["togglex"]["onoff"], 1)

    def test_raw_and_effective_abilities_are_exposed(self):
        data = {
            "schema_version": 4,
            "profile": {
                "id": "meross.schema4.abilities",
                "version": "1",
                "requires_engine": ">=3.0",
            },
            "match": {"kind": "device", "type": ["mss310"]},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{
                "name": "meross.toggle",
                "version": "2",
                "options": {"entity": "switch"},
            }],
            "exceptions": {"abilities": {"add": [{
                "ability": "Appliance.Control.ElectricityX",
                "reason": "fixture",
            }]}},
        }
        profile = ProfileMeta(
            id="meross.schema4.abilities",
            version="1",
            source="test",
            digest=None,
            requires_engine=">=3.0",
            data=data,
        )

        compiled = compile_profile(profile, ["Appliance.Control.ToggleX"])

        # Caller-supplied compiler input frozen before exceptions...
        self.assertEqual(compiled.abilities, ("Appliance.Control.ToggleX",))
        # ...effective set stored after the exception.
        self.assertEqual(
            compiled.effective_abilities,
            ("Appliance.Control.ElectricityX", "Appliance.Control.ToggleX"))
        self.assertFalse(compiled.abilities_unknown)
        self.assertIn("switch", compiled.entities)

        unknown = compile_profile(profile, None)
        self.assertEqual(unknown.abilities, ())
        self.assertTrue(unknown.abilities_unknown)
        self.assertEqual(unknown.errors, [])
        self.assertIn("switch", unknown.entities)
        self.assertEqual(
            unknown.effective_abilities, ("Appliance.Control.ElectricityX",))

        empty = compile_profile(profile, [])
        self.assertEqual(empty.abilities, ())
        self.assertFalse(empty.abilities_unknown)
        self.assertEqual(empty.effective_abilities, unknown.effective_abilities)
        self.assertEqual(empty.entities, {})
        self.assertTrue(any(
            "no capability selected" in error for error in empty.errors))
        # Identical raw/effective tuples do not imply identical semantics:
        # only None marks the caller input as unknown and keeps the optimistic
        # capability admission used by this fixture.

    def _energy_profile(self, entities):
        return {
            "schema_version": 4,
            "profile": {
                "id": "meross.mss310.v4",
                "version": "1",
                "requires_engine": ">=3.1",
            },
            "match": {"kind": "device", "type": ["mss310"]},
            "payloads": {
                "Appliance.Control.ToggleX": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["SET", "SETACK", "PUSH"],
                    "content": "control",
                    "fields": {},
                },
                "Appliance.Control.Electricity": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["GETACK", "PUSH"],
                    "content": "sensor_fast",
                    "fields": {},
                },
            },
            "entities": entities,
            "modules": [
                {"name": "meross.toggle", "version": "2",
                 "options": {"entity": "switch"}},
                {"name": "meross.energy", "version": "2",
                 "options": {"source": "power"}},
            ],
        }

    def _entities(self, with_consumption=True):
        entities = [
            {"key": "switch", "platform": "switch", "channel": 0},
            {"key": "power", "platform": "sensor", "channel": 0},
            {"key": "voltage", "platform": "sensor", "channel": 0},
            {"key": "current", "platform": "sensor", "channel": 0},
        ]
        if with_consumption:
            entities.append(
                {"key": "consumption", "platform": "sensor", "channel": 0})
        return entities

    def _compile(self, data, abilities):
        profile = ProfileMeta(
            id=data["profile"]["id"],
            version=data["profile"]["version"],
            source="test",
            digest=None,
            requires_engine=data["profile"]["requires_engine"],
            data=data,
        )
        return compile_profile(profile, abilities)

    def test_mss310_energy_profile_compiles(self):
        data = self._energy_profile(self._entities())
        compiled = self._compile(
            data, ["Appliance.Control.ToggleX",
                   "Appliance.Control.Electricity"])

        self.assertEqual(compiled.errors, [])
        self.assertEqual(
            set(compiled.entities),
            {"switch", "power", "voltage", "current", "consumption",
             "energy_total", "energy_today", "energy_hour"})
        self.assertIsNotNone(compiled.energy)
        for key in ("energy_total", "energy_today", "energy_hour"):
            self.assertIn(key, compiled.plans)

    def test_mss305_profile_skips_consumption(self):
        data = self._energy_profile(self._entities(False))
        compiled = self._compile(
            data, ["Appliance.Control.ToggleX",
                   "Appliance.Control.Electricity"])

        self.assertEqual(compiled.errors, [])
        self.assertNotIn("consumption", compiled.entities)
        self.assertIn("energy_total", compiled.entities)

    def test_mss110_switch_only_has_no_energy(self):
        data = self._energy_profile(
            [{"key": "switch", "platform": "switch", "channel": 0}])
        data["modules"] = [{
            "name": "meross.toggle", "version": "2",
            "options": {"entity": "switch"},
        }]
        compiled = self._compile(data, ["Appliance.Control.ToggleX"])

        self.assertEqual(compiled.errors, [])
        self.assertEqual(set(compiled.entities), {"switch"})
        self.assertIsNone(compiled.energy)


    def test_light_profile_uses_light_and_toggle_capabilities(self):
        data = {
            "schema_version": 4,
            "profile": {
                "id": "meross.msl610.v4", "version": "1",
                "requires_engine": ">=3.2",
            },
            "match": {"kind": "device", "type": ["msl610"]},
            "payloads": {
                "Appliance.Control.Light": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["SET", "SETACK", "PUSH"],
                    "content": "control", "fields": {},
                },
                "Appliance.Control.ToggleX": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["SET", "SETACK", "PUSH"],
                    "content": "control", "fields": {},
                },
            },
            "entities": [{"key": "light", "platform": "light",
                          "channel": 0}],
            "modules": [{
                "name": "meross.light", "version": "2",
                "options": {"entity": "light"},
            }],
        }
        profile = ProfileMeta(
            id="meross.msl610.v4", version="1", source="test", digest=None,
            requires_engine=">=3.2", data=data)
        compiled = compile_profile(
            profile, ["Appliance.Control.Light",
                      "Appliance.Control.ToggleX"])
        self.assertEqual(compiled.errors, [])
        light = compiled.entities["light"]
        self.assertEqual(light.state.fields["brightness"].path,
                         "light.luminance")
        self.assertEqual(light.movement.fields["onoff"].path, "onoff")
        self.assertIn("set_color_temp", light.commands)


    def test_family_builder_compiles_without_abilities(self):
        data = {
            "schema_version": 4,
            "profile": {
                "id": "meross.mrs100.v4", "version": "1",
                "requires_engine": ">=3.2",
            },
            "match": {"kind": "device", "type": ["mrs100"]},
            "payloads": {
                "Appliance.RollerShutter.State": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["GETACK", "PUSH"],
                    "content": "state", "fields": {},
                },
                "Appliance.RollerShutter.Position": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["SET", "SETACK", "PUSH"],
                    "content": "control", "fields": {},
                },
                "Appliance.RollerShutter.Config": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["SET", "SETACK", "PUSH"],
                    "content": "config", "fields": {},
                },
                "Appliance.RollerShutter.Adjust": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["SET", "SETACK", "PUSH"],
                    "content": "control", "fields": {},
                },
                "Appliance.Control.Light": {
                "x-allow-overlap": "Legacy test fixture.",
                    "methods": ["SET", "SETACK", "PUSH"],
                    "content": "control", "fields": {},
                },
            },
            "entities": [
                {"key": key, "platform": platform, "channel": 0}
                for key, platform in (
                    ("cover", "cover"), ("position", "number"),
                    ("open_duration", "number"), ("close_duration", "number"),
                    ("start_calibration", "button"), ("backlight", "switch"),
                    ("backlight_level", "number"))
            ],
            "modules": [{"name": "meross.cover", "version": "2",
                         "options": {}}],
        }
        compiled = compile_profile(ProfileMeta(
            id="meross.mrs100.v4", version="1", source="test", digest=None,
            requires_engine=">=3.2", data=data), [])
        self.assertEqual(compiled.errors, [])
        self.assertIn("cover", compiled.entities)

    def test_spec_aligned_light_module_owns_payloads_and_defaults(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.light.v3", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"kind": "device", "type": ["msl610"],
                      "abilities": {"all": ["Appliance.Control.Light",
                                            "Appliance.Control.ToggleX"]}},
            "entities": [{"key": "light", "platform": "light",
                          "channel": 0}],
            "modules": [{"name": "meross.light", "version": "3",
                         "options": {}}],
        }
        compiled = compile_profile(ProfileMeta(
            id="test.light.v3", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data),
            ["Appliance.Control.Light", "Appliance.Control.ToggleX"])
        self.assertEqual(compiled.errors, [])
        self.assertIn("Appliance.Control.Light", compiled.namespaces)
        self.assertIn("Appliance.Control.ToggleX", compiled.namespaces)
        self.assertEqual(compiled.entities["light"].platform, "light")

    def test_documented_overlap_and_schema(self):
        import json

        schema = json.loads((CUSTOM / "device_profiles" /
                             "schema_v4.json").read_text(encoding="utf-8"))
        properties = schema["$defs"]["payload"]["properties"]
        self.assertIn("x-allow-overlap", properties)
        data = {
            "schema_version": 4,
            "profile": {"id": "test.overlap", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["msl610"]},
            "payloads": {
                "Appliance.Control.Light": {
                    "x-allow-overlap": "firmware variant",
                    "methods": ["GETACK", "PUSH"],
                    "content": "control",
                    "fields": {"light": {"type": "object"}},
                },
            },
            "entities": [{"key": "light", "platform": "light",
                          "channel": 0}],
            "modules": [{"name": "meross.light", "version": "3",
                         "options": {}}],
        }
        abilities = ["Appliance.Control.Light",
                     "Appliance.Control.ToggleX"]
        compiled = compile_profile(ProfileMeta(
            id="test.overlap", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data), abilities)
        self.assertEqual(compiled.errors, [])
        data["payloads"]["Appliance.Control.Light"].pop("x-allow-overlap")
        rejected = compile_profile(ProfileMeta(
            id="test.overlap", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data), abilities)
        self.assertTrue(rejected.errors)



    def test_m3_2_b_capabilities_own_payloads(self):
        from profile_engine.builtin import DEFAULT_CAPABILITIES

        expected = (
            ("meross.cap.energy.electricity",
             "Appliance.Control.Electricity"),
            ("meross.cap.energy.electricityx",
             "Appliance.Control.ElectricityX"),
            ("meross.cap.energy.consumptionx",
             "Appliance.Control.ConsumptionX"),
            ("meross.cap.energy.consumptionh",
             "Appliance.Control.ConsumptionH"),
            ("meross.cap.thermostat.mode",
             "Appliance.Control.Thermostat.Mode"),
            ("meross.cap.thermostat.schedule",
             "Appliance.Control.Thermostat.Schedule"),
            ("meross.cap.garage.door", "Appliance.GarageDoor.State"),
            ("meross.cap.garage.config",
             "Appliance.GarageDoor.MultipleConfig"),
            ("meross.cap.hub.online", "Appliance.System.Online"),
        )
        for name, namespace in expected:
            capability = DEFAULT_CAPABILITIES.find(name, "^2")
            self.assertIsNotNone(capability, name)
            self.assertIn(namespace, capability.payloads, name)

    def test_entity_plan_carries_provenance(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.plan", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["msl610"]},
            "entities": [{"key": "light", "platform": "light",
                          "channel": 0}],
            "modules": [{"name": "meross.light", "version": "3",
                         "options": {}}],
        }
        compiled = compile_profile(ProfileMeta(
            id="test.plan", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data),
            ["Appliance.Control.Light", "Appliance.Control.ToggleX"])
        self.assertEqual(compiled.errors, [])
        plan = compiled.plans["light"]
        self.assertEqual(
            plan.field_provenance("brightness").name,
            "meross.cap.light.light")
        self.assertEqual(
            plan.command_provenance("turn_on").name,
            "meross.cap.light.light")


    def test_toggle_and_energy_v3_modules(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.mss.v3", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["mss305"]},
            "entities": [
                {"key": "switch", "platform": "switch", "channel": 0},
                {"key": "power", "platform": "sensor", "channel": 0},
                {"key": "voltage", "platform": "sensor", "channel": 0},
                {"key": "current", "platform": "sensor", "channel": 0},
            ],
            "modules": [
                {"name": "meross.toggle", "version": "3",
                 "options": {}},
                {"name": "meross.energy", "version": "3",
                 "options": {"source": "power"}},
            ],
        }
        compiled = compile_profile(ProfileMeta(
            id="test.mss.v3", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data),
            ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
        self.assertEqual(compiled.errors, [])
        self.assertIn("switch", compiled.plans)
        self.assertIn("power", compiled.plans)
        self.assertEqual(
            compiled.plans["switch"].command_provenance("turn_on").name,
            "meross.cap.onoff.togglex")

    def test_thermostat_garage_hub_v3_modules(self):
        cases = (
            ({"key": "climate", "platform": "climate", "channel": 0},
             {"name": "meross.thermostat", "version": "3",
              "options": {"family": "mts200"}},
             ["Appliance.Control.Thermostat.Mode"]),
            ({"key": "door", "platform": "cover", "channel": 0},
             {"name": "meross.garage", "version": "3", "options": {}},
             ["Appliance.GarageDoor.State"]),
            ({"key": "online", "platform": "binary_sensor"},
             {"name": "meross.hub", "version": "3", "options": {}},
             ["Appliance.System.Online"]),
        )
        for entity, module, abilities in cases:
            data = {
                "schema_version": 4,
                "profile": {"id": "test.family.v3", "version": "1",
                            "requires_engine": ">=3.3"},
                "match": {"type": ["test"]},
                "entities": [entity],
                "modules": [module],
            }
            compiled = compile_profile(ProfileMeta(
                id="test.family.v3", version="1", source="test",
                digest=None, requires_engine=">=3.3", data=data), abilities)
            self.assertEqual(compiled.errors, [], module["name"])
            self.assertTrue(compiled.plans, module["name"])

    def test_activated_slim_toggle_energy_profile(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.mss305.v4s", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["mss305"]},
            "entities": [
                {"key": "switch", "platform": "switch", "channel": 0},
                {"key": "power", "platform": "sensor", "channel": 0},
                {"key": "voltage", "platform": "sensor", "channel": 0},
                {"key": "current", "platform": "sensor", "channel": 0},
            ],
            "modules": [
                {"name": "meross.toggle", "version": "3",
                 "options": {}},
                {"name": "meross.energy", "version": "3",
                 "options": {"source": "power"}},
            ],
        }
        compiled = compile_profile(ProfileMeta(
            id="test.mss305.v4s", version="1", source="test",
            digest=None, requires_engine=">=3.3", data=data),
            ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
        self.assertEqual(compiled.errors, [])
        self.assertIn("switch", compiled.plans)
        self.assertIn("power", compiled.plans)
        self.assertEqual(compiled.entities["power"].name, "Power")

    def test_engine_manifest_preserves_entity_contracts(self):
        modules = {
            item["name"]: item for item in build_engine_manifest()["modules"]
        }
        toggle = modules["meross.toggle"]["provides"]["entities"]
        assert toggle[0]["key"] == "switch"
        assert toggle[0]["platform"] == "switch"
        assert toggle[0]["defaults"] == {}
        for module in modules.values():
            for entity in module["provides"]["entities"]:
                assert set(("key", "platform", "defaults")) <= set(entity)



    def test_manifest_contract_hashes_are_recomputable(self):
        for entry in build_engine_manifest()["modules"]:
            published = dict(entry)
            expected = published.pop("contract_hash")
            body = json.dumps(
                published, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False).encode("utf-8")
            assert hashlib.sha256(body).hexdigest() == expected

    def test_generated_capabilities_expose_contract_metadata(self):
        for entry in build_engine_manifest()["capabilities"]:
            assert entry["kind"] == "capability"
            assert entry["contract"]["version"] == entry["version"]
            assert isinstance(entry["contract"]["semantics"], str)

    def test_options_and_priority_are_enforced(self):
        from profile_engine.capabilities import (
            CapabilityDefinition, CapabilityRegistry)
        from profile_engine.compiler_v4 import compile_profile_v4
        from profile_engine.entity_modules import (
            CapabilityCandidate, CapabilityGroup, EntityModuleDefinition,
            EntityModuleRegistry, EntityTemplate, FieldBinding)

        cap_a = CapabilityDefinition(
            name="test.cap.a", version="1", priority=30,
            fields={"value": {"type": "number"}},
            state={"namespace": "test.ns", "fields": {"value": "value"}})
        cap_b = CapabilityDefinition(
            name="test.cap.b", version="1", priority=10,
            fields={"value": {"type": "number"}},
            state={"namespace": "test.ns", "fields": {"value": "value"}})
        module = EntityModuleDefinition(
            name="test.module", version="1", min_engine=">=3.0",
            entities=(EntityTemplate(
                key="switch", platform="switch", expose_capabilities=True,
                state=(FieldBinding("group", "value", "value"),)),),
            composes=(CapabilityGroup("group", (
                CapabilityCandidate("test.cap.a", "^1", 10),
                CapabilityCandidate("test.cap.b", "^1", 10))),),
            options_schema={"type": "object", "additionalProperties": True})
        profile = ProfileMeta(
            id="test.options", version="1", source="test", digest=None,
            requires_engine=">=3.3",
            data={
                "schema_version": 4,
                "profile": {"id": "test.options", "version": "1",
                            "requires_engine": ">=3.3"},
                "match": {"type": ["test"]},
                "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
                "entities": [{"key": "switch", "platform": "switch",
                              "channel": 0}],
                "modules": [{"name": "test.module", "version": "1",
                             "options": {"capabilities": {
                                 "group": {"priority": 20}}}}],
            })
        compiled = compile_profile_v4(
            profile, None,
            capabilities=CapabilityRegistry([cap_a, cap_b]),
            entity_modules=EntityModuleRegistry([module]))
        assert compiled.errors == []
        assert compiled.entities["switch"].capabilities

    def test_raw_identity_is_compiled(self):
        from profile_engine.compiler_v4 import compile_profile_v4
        data = {
            "schema_version": 4,
            "profile": {"id": "test.raw", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
            "entities": [{
                "key": "legacy", "platform": "switch", "channel": 0,
                "raw": True,
                "state": {"namespace": "test.ns",
                          "fields": {"value": "value"}},
            }],
            "modules": [],
        }
        compiled = compile_profile_v4(ProfileMeta(
            id="test.raw", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data))
        assert compiled.errors == []
        assert "legacy" in compiled.entities

    def test_exception_adds_a_missing_ability(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.exception", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["mss310"]},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{"name": "meross.toggle", "version": "2",
                         "options": {"entity": "switch"}}],
            "exceptions": {"abilities": {"add": [{
                "ability": "Appliance.Control.ToggleX",
                "reason": "functional fixture",
                "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
            }]}},
        }
        compiled = compile_profile(ProfileMeta(
            id="test.exception", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data), [])
        assert compiled.errors == []
        assert "switch" in compiled.entities

    def test_namespace_observe_registers_a_minimal_namespace(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.nsobs", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "entities": [],
            "modules": [],
            "exceptions": {"namespaces": {"observe": [{
                "namespace": "Appliance.Hub.Bind",
                "reason": "PUSHed but not advertised",
                "evidence": {"kind": "test", "id": "x",
                             "date": "2026-12-13"},
            }]}},
        }
        compiled = compile_profile(ProfileMeta(
            id="test.nsobs", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data), [])
        assert compiled.errors == []
        assert "Appliance.Hub.Bind" in compiled.namespaces

    def test_module_quirk_requires_profile_invocation(self):
        from profile_engine.capabilities import CapabilityRegistry
        from profile_engine.compiler_v4 import compile_profile_v4
        from profile_engine.entity_modules import (
            EntityModuleDefinition, EntityModuleRegistry, EntityTemplate,
            ModuleBuild)
        module = EntityModuleDefinition(
            name="test.quirks", version="1", min_engine=">=3.0",
            entities=(EntityTemplate(key="switch", platform="switch"),),
            quirks=({"name": "garage_door", "version": "1",
                     "entities": ("switch",)},),
            builder=lambda context: ModuleBuild(entities=({
                "key": "switch", "platform": "switch",
                "state": {"namespace": "test.ns",
                          "fields": {"value": "value"}},
            },)))
        data = {
            "schema_version": 4,
            "profile": {"id": "test.quirks", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
            "entities": [{"key": "switch", "platform": "switch",
                          "channel": 0}],
            "modules": [{"name": "test.quirks", "version": "1",
                         "options": {}, "quirks": [{
                             "name": "garage_door", "params": {"level": 2}}]}],
        }
        compiled = compile_profile_v4(
            ProfileMeta(id="test.quirks", version="1", source="test",
                        digest=None, requires_engine=">=3.3", data=data),
            None, capabilities=CapabilityRegistry(),
            entity_modules=EntityModuleRegistry([module]))
        assert compiled.errors == []
        assert any(item["name"] == "garage_door"
                   for item in compiled.entities["switch"].quirks)

    def test_exception_firmware_and_provenance(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.firmware", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["mss310"]},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{"name": "meross.toggle", "version": "2",
                         "options": {"entity": "switch"}}],
            "exceptions": {"abilities": {"add": [{
                "ability": "Appliance.Control.ToggleX",
                "reason": "fixture",
                "evidence": {"kind": "test", "id": "x",
                             "date": "2026-12-13"},
                "firmware": ">=7.6.20 <8.0",
            }]}},
        }
        profile = ProfileMeta(
            id="test.firmware", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data)
        matched = compile_profile(profile, [], firmware="7.7.0")
        unknown = compile_profile(profile, [], firmware=None)
        assert "switch" in matched.entities
        assert "switch" not in unknown.entities
        assert matched.exceptions[0]["applied"] is True
        assert unknown.exceptions[0]["applied"] is False

    def test_invalid_exception_firmware_is_stable(self):
        data = {
            "schema_version": 4,
            "profile": {
                "id": "test.invalid.firmware", "version": "1",
                "requires_engine": ">=3.3",
            },
            "match": {"type": ["test"]},
            "entities": [],
            "modules": [],
            "exceptions": {"abilities": {"add": [{
                "ability": "Appliance.Control.ToggleX",
                "firmware": "garbage",
            }]}},
        }
        profile = ProfileMeta(
            id="test.invalid.firmware", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data)

        compiled = compile_profile(profile, [], firmware=None)

        assert compiled.errors == [
            "exceptions.abilities.add[0].firmware: invalid firmware constraint"]
        assert compiled.exceptions[0]["applied"] is False
        assert compiled.effective_abilities == ()

    def test_observe_and_ignore_admission(self):
        def make_profile(with_ignore):
            exceptions = {"namespaces": {"observe": [{
                "namespace": "Appliance.Control.ToggleX",
                "activate": "meross.cap.onoff.togglex",
            }]}}
            if with_ignore:
                exceptions["abilities"] = {"ignore": [{
                    "ability": "Appliance.Control.ToggleX",
                }]}
            return ProfileMeta(
                id="test.observe.ignore", version="1", source="test", digest=None,
                requires_engine=">=3.3",
                data={
                    "schema_version": 4,
                    "profile": {
                        "id": "test.observe.ignore", "version": "1",
                        "requires_engine": ">=3.3",
                    },
                    "match": {"type": ["test"]},
                    "entities": [{
                        "key": "switch", "platform": "switch", "channel": 0,
                    }],
                    "modules": [{
                        "name": "meross.toggle", "version": "2",
                        "options": {"entity": "switch"},
                    }],
                    "exceptions": exceptions,
                })

        observed = compile_profile(make_profile(False), [])
        vetoed = compile_profile(make_profile(True), [])
        unknown = compile_profile(make_profile(True), None)

        assert observed.errors == []
        assert "switch" in observed.entities
        assert "switch" not in vetoed.entities
        assert ("meross.cap.onoff.togglex: explicitly ignored ability "
                "'Appliance.Control.ToggleX' is required") in vetoed.errors
        assert "switch" in unknown.entities
        assert unknown.abilities_unknown is True
        assert not any("explicitly ignored ability" in error
                       for error in unknown.errors)

    def test_profile_compiler_cache_includes_firmware(self):
        from profile_engine.compiler import ProfileCompiler
        data = {
            "schema_version": 3,
            "profile": {"id": "test.cache", "version": "1"},
            "match": {"type": ["test"]},
            "entities": [],
            "payloads": {},
        }
        profile = ProfileMeta(
            id="test.cache", version="1", source="test", digest="h",
            requires_engine=None, data=data)
        compiler = ProfileCompiler()
        first = compiler.compile(profile, [], firmware="7.6.20")
        same = compiler.compile(profile, [], firmware="7.6.20")
        other = compiler.compile(profile, [], firmware="8.3.7")
        assert first is same
        assert first is not other

    def test_exception_activates_declared_module_subset(self):
        from profile_engine.capabilities import CapabilityRegistry
        from profile_engine.compiler_v4 import compile_profile_v4
        from profile_engine.entity_modules import (
            EntityModuleDefinition, EntityModuleRegistry, EntityTemplate,
            ModuleBuild)
        module = EntityModuleDefinition(
            name="test.activate", version="1", min_engine=">=3.0",
            entities=(EntityTemplate(key="switch", platform="switch"),),
            builder=lambda context: ModuleBuild(entities=({
                "key": "switch", "platform": "switch",
                "state": {"namespace": "test.ns",
                          "fields": {"value": "value"}},
            },)))
        data = {
            "schema_version": 4,
            "profile": {"id": "test.activate", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
            "entities": [{"key": "switch", "platform": "switch",
                          "channel": 0}],
            "modules": [{"name": "test.activate", "version": "1",
                         "options": {}}],
            "exceptions": {"abilities": {"add": [{
                "ability": "Appliance.Test", "reason": "test",
                "evidence": {"kind": "test", "id": "x",
                             "date": "2026-12-13"},
                "activate": "test.activate", "entities": ["switch"],
            }]}},
        }
        compiled = compile_profile_v4(
            ProfileMeta(id="test.activate", version="1", source="test",
                        digest=None, requires_engine=">=3.3", data=data),
            None, capabilities=CapabilityRegistry(),
            entity_modules=EntityModuleRegistry([module]))
        assert compiled.errors == []
        assert compiled.exceptions[0]["used_by"] == ["test.activate"]

    def test_unknown_schema_version_is_rejected(self):
        data = {"schema_version": 5, "profile": {"id": "test"}}
        compiled = compile_profile(ProfileMeta(
            id="test", version="1", source="test", digest=None,
            requires_engine=None, data=data))
        assert any("unknown schema_version" in error
                   for error in compiled.errors)

    def test_schema4_requires_engine_is_mandatory(self):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.missing", "version": "1"},
            "match": {"type": ["test"]},
            "entities": [],
            "modules": [],
        }
        compiled = compile_profile(ProfileMeta(
            id="test.missing", version="1", source="test", digest=None,
            requires_engine=None, data=data))
        assert any("requires_engine" in error for error in compiled.errors)

    def test_optional_energy_module_absence_at_runtime(self):
        from profile_engine import DeviceRuntime
        data = {
            "schema_version": 4,
            "profile": {"id": "test.mss.optional", "version": "1",
                        "requires_engine": ">=3.4.0"},
            "match": {"type": ["mss"]},
            "entities": [
                {"key": "switch", "platform": "switch", "channel": 0},
                {"key": "power", "platform": "sensor", "channel": 0},
                {"key": "voltage", "platform": "sensor", "channel": 0},
                {"key": "current", "platform": "sensor", "channel": 0},
                {"key": "consumption", "platform": "sensor", "channel": 0},
            ],
            "modules": [
                {"name": "meross.toggle", "version": "3", "options": {
                    "entity": "switch",
                    "capabilities": {"onoff": {
                        "select": "meross.cap.onoff.togglex",
                        "options": {"payload_shape": "object"},
                    }},
                }},
                {"name": "meross.energy", "version": "3", "optional": True,
                 "options": {"source": "power", "capabilities": {
                     "electricity": {
                         "select": "meross.cap.energy.electricity",
                     },
                 }}},
            ],
        }
        profile = ProfileMeta(
            id="test.mss.optional", version="1", source="test", digest=None,
            requires_engine=">=3.4.0", data=data)
        without = compile_profile(profile, ["Appliance.Control.ToggleX"])
        assert without.errors == []
        assert set(without.entities) == {"switch"}
        assert without.energy is None
        runtime = DeviceRuntime("u1", without)
        assert "power" not in runtime.entities
        assert "energy_total" not in runtime.entities

        active = compile_profile(profile, [
            "Appliance.Control.ToggleX",
            "Appliance.Control.Electricity",
        ])
        assert active.errors == []
        assert "energy_total" in active.entities
        runtime = DeviceRuntime("u1", active)
        runtime.dispatch("Appliance.Control.Electricity", "PUSH", {
            "channel": 0,
            "electricity": {"power": 1000, "voltage": 2300, "current": 500},
        })
        assert "consumption" in runtime.entities
        assert "value" not in runtime.entities["consumption"].values
        assert "energy_total" in runtime.entities



if __name__ == "__main__":
    unittest.main()
