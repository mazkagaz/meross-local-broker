"""Spec alignment checks for capability payloads and module defaults."""
from dataclasses import asdict
from pathlib import Path

import yaml
import pytest

from profile_engine import DeviceRuntime, ProfileMeta, compile_profile
from profile_engine.builtin import DEFAULT_CAPABILITIES, DEFAULT_ENTITY_MODULES

PROFILES = Path(__file__).with_name("device_profiles")
M3_PROFILES = (Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "m3")


def _compile(name, abilities):
    data = yaml.safe_load((PROFILES / name).read_text(encoding="utf-8"))
    return compile_profile(ProfileMeta(
        id=data["profile"]["id"], version=data["profile"].get("version"),
        source="test", digest=None,
        requires_engine=data["profile"].get("requires_engine"), data=data,
    ), abilities)


def _normalized(compiled):
    result = {}
    for key, entity in compiled.entities.items():
        item = asdict(entity)
        for field in ("capabilities", "requires"):
            item.pop(field, None)
        result[key] = item
    return result


def test_capability_v2_owns_payloads():
    capability = DEFAULT_CAPABILITIES.find(
        "meross.cap.cover.rollershutter", "^2")
    assert capability is not None
    assert "Appliance.RollerShutter.State" in capability.payloads
    assert "payloads" in capability.contract()


def test_module_v3_manifest_exposes_defaults():
    module = DEFAULT_ENTITY_MODULES.get("meross.cover", "3")
    assert module is not None
    entities = module.manifest()["provides"]["entities"]
    position = next(item for item in entities if item["key"] == "position")
    assert position["defaults"]["unit"] == "%"


def test_slim_profiles_keep_schema3_entities():
    cases = (
        ("msl610.yaml", "msl610_v4s.yaml",
         ["Appliance.Control.Light", "Appliance.Control.ToggleX"]),
        ("mrs100.yaml", "mrs100_v4s.yaml",
         ["Appliance.RollerShutter.State", "Appliance.RollerShutter.Position",
          "Appliance.RollerShutter.Config", "Appliance.RollerShutter.Adjust",
          "Appliance.Control.Light"]),
    )
    for v3_name, v4_name, abilities in cases:
        v3 = _compile(v3_name, abilities)
        v4 = _compile(v4_name, abilities)
        assert v4.errors == []
        assert _normalized(v3) == _normalized(v4)


def test_profile_payload_cannot_redeclare_capability_namespace():
    data = yaml.safe_load(
        (PROFILES / "mrs100_v4s.yaml").read_text(encoding="utf-8"))
    data["payloads"] = {
        "Appliance.RollerShutter.Position": {
            "methods": ["GETACK", "PUSH"],
            "content": "control",
            "fields": {},
        },
    }
    compiled = compile_profile(ProfileMeta(
        id="test.overlap", version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data), [
            "Appliance.RollerShutter.State",
            "Appliance.RollerShutter.Position",
            "Appliance.RollerShutter.Config",
            "Appliance.RollerShutter.Adjust", "Appliance.Control.Light",
        ])
    assert any("cannot be declared in profile payloads" in error
               for error in compiled.errors)


def test_every_module_entity_exposes_defaults():
    for module in DEFAULT_ENTITY_MODULES.manifest():
        for entity in module["provides"]["entities"]:
            assert isinstance(entity.get("defaults"), dict), (
                module["name"], module["version"], entity["key"])


def test_dormant_module_defaults_match_schema3_metadata():
    modules = {
        (item["name"], item["version"]): item
        for item in DEFAULT_ENTITY_MODULES.manifest()
    }
    garage = modules[("meross.garage", "2")]["provides"]["entities"][0]
    assert garage["defaults"] == {
        "name": "Garage door", "device_class": "garage"}
    hub = modules[("meross.hub", "2")]["provides"]["entities"][0]
    assert hub["defaults"]["entity_category"] == "diagnostic"
    thermostat = modules[("meross.thermostat", "2")]["provides"]["entities"][0]
    assert thermostat["defaults"]["capabilities"]["min_temp"] == 5


def test_documented_overlap_allows_profile_override():
    data = yaml.safe_load(
        (PROFILES / "mrs100_v4s.yaml").read_text(encoding="utf-8"))
    data["payloads"] = {
        "Appliance.RollerShutter.Position": {
            "x-allow-overlap": "MRS100 firmware reports a signed position",
            "methods": ["GETACK", "PUSH"],
            "content": "control",
            "fields": {"position": {"type": "integer"}},
        },
    }
    compiled = compile_profile(ProfileMeta(
        id="test.overlap-allowed", version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data), [
            "Appliance.RollerShutter.State",
            "Appliance.RollerShutter.Position",
            "Appliance.RollerShutter.Config",
            "Appliance.RollerShutter.Adjust", "Appliance.Control.Light",
        ])
    assert compiled.errors == []
    position = compiled.namespaces["Appliance.RollerShutter.Position"]
    assert position.fields["position"] == {"type": "integer"}


def test_empty_overlap_justification_is_rejected():
    data = yaml.safe_load(
        (PROFILES / "mrs100_v4s.yaml").read_text(encoding="utf-8"))
    data["payloads"] = {
        "Appliance.RollerShutter.Position": {
            "x-allow-overlap": "",
            "methods": ["GETACK", "PUSH"],
            "content": "control",
            "fields": {},
        },
    }
    compiled = compile_profile(ProfileMeta(
        id="test.overlap-empty", version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data), [
            "Appliance.RollerShutter.State",
            "Appliance.RollerShutter.Position",
            "Appliance.RollerShutter.Config",
            "Appliance.RollerShutter.Adjust", "Appliance.Control.Light",
        ])
    assert any("non-empty x-allow-overlap" in error
               for error in compiled.errors)


def test_m3_2_b_capabilities_own_their_payloads():
    expected = {
        ("meross.cap.energy.electricity", "Appliance.Control.Electricity"),
        ("meross.cap.energy.electricityx", "Appliance.Control.ElectricityX"),
        ("meross.cap.energy.consumptionx", "Appliance.Control.ConsumptionX"),
        ("meross.cap.energy.consumptionh", "Appliance.Control.ConsumptionH"),
        ("meross.cap.thermostat.mode", "Appliance.Control.Thermostat.Mode"),
        ("meross.cap.thermostat.schedule",
         "Appliance.Control.Thermostat.Schedule"),
        ("meross.cap.garage.door", "Appliance.GarageDoor.State"),
        ("meross.cap.garage.config",
         "Appliance.GarageDoor.MultipleConfig"),
        ("meross.cap.hub.online", "Appliance.System.Online"),
    }
    for name, namespace in expected:
        capability = DEFAULT_CAPABILITIES.find(name, "^2")
        assert capability is not None, name
        assert namespace in capability.payloads, name


def test_m3_2_b_namespaces_are_globally_owned():
    for namespace in (
            "Appliance.Control.Electricity", "Appliance.Control.ElectricityX",
            "Appliance.Control.ConsumptionX", "Appliance.Control.ConsumptionH",
            "Appliance.Control.Thermostat.Mode",
            "Appliance.Control.Thermostat.Schedule",
            "Appliance.GarageDoor.State",
            "Appliance.GarageDoor.MultipleConfig",
            "Appliance.System.Online"):
        data = {
            "schema_version": 4,
            "profile": {"id": "test.owned", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": {namespace: {
                "methods": ["GETACK", "PUSH"], "content": "state",
                "fields": {}}},
            "entities": [],
            "modules": [],
        }
        meta = ProfileMeta(
            id="test.owned", version="1", source="test", digest=None,
            requires_engine=">=3.3", data=data)
        compiled = compile_profile(meta, [])
        assert any(namespace in error for error in compiled.errors), namespace
        data["payloads"][namespace]["x-allow-overlap"] = "capture variant"
        allowed = compile_profile(meta, [])
        assert not any(namespace in error for error in allowed.errors), namespace


def test_entity_plan_carries_provenance():
    compiled = _compile("msl610_v4s.yaml", [
        "Appliance.Control.Light", "Appliance.Control.ToggleX"])
    assert compiled.errors == []
    plan = compiled.plans["light"]
    assert plan.field_provenance("brightness").name == (
        "meross.cap.light.light")
    assert plan.field_provenance("onoff", movement=True).name == (
        "meross.cap.onoff.togglex")
    assert plan.command_provenance("turn_on").name == (
        "meross.cap.light.light")


def test_entity_plan_rejects_duplicate_entity_key():
    from profile_engine.builtin import DEFAULT_CAPABILITIES
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup, EntityModuleDefinition,
        EntityModuleRegistry, EntityTemplate,
    )

    candidate = CapabilityCandidate(
        "meross.cap.light.light", "^2", 10)
    module = EntityModuleDefinition(
        name="test.plan", version="1", min_engine=">=3.3",
        entities=(
            EntityTemplate(key="light", platform="light"),
            EntityTemplate(key="light", platform="light"),
        ),
        composes=(CapabilityGroup("light", (candidate,)),),
    )
    data = {
        "schema_version": 4,
        "profile": {"id": "test.plan", "version": "1",
                    "requires_engine": ">=3.3"},
        "match": {"type": ["test"]},
        "entities": [{"key": "light", "platform": "light", "channel": 0}],
        "modules": [{"name": "test.plan", "version": "1", "options": {}}],
    }
    compiled = compile_profile_v4(
        ProfileMeta(id="test.plan", version="1", source="test", digest=None,
                    requires_engine=">=3.3", data=data),
        ["Appliance.Control.Light", "Appliance.Control.ToggleX"],
        capabilities=DEFAULT_CAPABILITIES,
        entity_modules=EntityModuleRegistry([module]))
    assert any("collision on entity key" in error
               for error in compiled.errors)


def test_energy_v3_skips_optional_consumption_for_electricityx():
    data = {
        "schema_version": 4,
        "profile": {"id": "test.energy.v3", "version": "1",
                    "requires_engine": ">=3.3"},
        "match": {"type": ["mss305"]},
        "entities": [
            {"key": "power", "platform": "sensor", "channel": 0},
            {"key": "voltage", "platform": "sensor", "channel": 0},
            {"key": "current", "platform": "sensor", "channel": 0},
        ],
        "modules": [{"name": "meross.energy", "version": "3",
                     "options": {"source": "power"}}],
    }
    compiled = compile_profile(ProfileMeta(
        id="test.energy.v3", version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data),
        ["Appliance.Control.ElectricityX"])
    assert compiled.errors == []
    assert "power" in compiled.entities
    assert "consumption" not in compiled.entities


def _runtime_v3(name, versions, abilities, uuid="u1"):
    data = yaml.safe_load((PROFILES / name).read_text(encoding="utf-8"))
    data["modules"] = [
        {**module, "version": versions.get(module["name"], module["version"])}
        for module in data["modules"]
    ]
    compiled = compile_profile(ProfileMeta(
        id=data["profile"]["id"], version=data["profile"]["version"],
        source="test", digest=None, requires_engine=">=3.3", data=data),
        abilities)
    return compiled, DeviceRuntime(uuid, compiled)


def test_mss310_v3_toggle_and_energy_runtime():
    versions = {"meross.toggle": "3", "meross.energy": "3"}
    abilities = ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"]
    compiled, runtime = _runtime_v3("mss310_v4.yaml", versions, abilities)
    assert compiled.errors == []
    assert compiled.entities["switch"].commands["turn_on"].payload == {
        "togglex": {"channel": "$channel", "onoff": 1}}
    runtime.dispatch("Appliance.Control.ToggleX", "PUSH", {
        "togglex": [{"channel": 0, "onoff": 1}]})
    assert runtime.entities["switch"].values["onoff"] == 1
    runtime.dispatch("Appliance.Control.Electricity", "PUSH", {
        "channel": 0,
        "electricity": {
            "power": 1234, "voltage": 2301, "current": 536,
            "consumption": 5000,
        },
    })
    assert runtime.entities["power"].values["value"] == pytest.approx(1.234)
    assert runtime.entities["voltage"].values["value"] == pytest.approx(230.1)
    assert runtime.entities["current"].values["value"] == pytest.approx(0.536)
    assert runtime.entities["consumption"].values["value"] == pytest.approx(5.0)


def test_mss305_v3_electricityx_runtime():
    versions = {"meross.toggle": "3", "meross.energy": "3"}
    compiled, runtime = _runtime_v3(
        "mss305_v4.yaml", versions,
        ["Appliance.Control.ToggleX", "Appliance.Control.ElectricityX"])
    assert compiled.errors == []
    assert "consumption" not in compiled.entities
    runtime.dispatch("Appliance.Control.ElectricityX", "PUSH", {
        "channel": 0,
        "electricityx": [{
            "channel": 0, "power": 2000, "voltage": 230, "current": 8,
        }],
    })
    assert runtime.entities["power"].values["value"] == 2.0
    assert runtime.entities["voltage"].values["value"] == 0.23
    assert runtime.entities["current"].values["value"] == 0.008


def _compile_versions(name, versions, abilities):
    root = M3_PROFILES if name.startswith(("mts", "garage_v4", "msh")) else PROFILES
    data = yaml.safe_load((root / name).read_text(encoding="utf-8"))
    data["modules"] = [
        {**module, "version": versions.get(module["name"], module["version"])}
        for module in data["modules"]
    ]
    return compile_profile(ProfileMeta(
        id=data["profile"]["id"], version=data["profile"]["version"],
        source="test", digest=None, requires_engine=">=3.3", data=data),
        abilities)


def test_thermostat_v3_matches_the_v2_modules():
    abilities = ["Appliance.Control.Thermostat.Mode"]
    for name in ("mts200_v4.yaml", "mts300_v4.yaml"):
        v2 = _compile_versions(name, {}, abilities)
        v3 = _compile_versions(name, {"meross.thermostat": "3"}, abilities)
        assert v3.errors == []
        assert _normalized(v2) == _normalized(v3)
        assert v3.entities["climate"].commands[
            "set_temperature"].value_scale in (10.0, 100.0)


def test_garage_v3_matches_the_v2_module():
    abilities = ["Appliance.GarageDoor.State"]
    v2 = _compile_versions("garage_v4.yaml", {}, abilities)
    v3 = _compile_versions(
        "garage_v4.yaml", {"meross.garage": "3"}, abilities)
    assert v3.errors == []
    assert _normalized(v2) == _normalized(v3)
    runtime = DeviceRuntime("u1", v3)
    runtime.dispatch("Appliance.GarageDoor.State", "PUSH", {
        "state": {"channel": 0, "open": 1}})
    assert runtime.entities["door"].values["open"] == 1


def test_hub_v3_matches_v2_and_keeps_subdevices():
    abilities = ["Appliance.System.Online"]
    v2 = _compile_versions("msh300_v4.yaml", {}, abilities)
    v3 = _compile_versions("msh300_v4.yaml", {"meross.hub": "3"}, abilities)
    assert v3.errors == []
    assert _normalized(v2) == _normalized(v3)
    assert len(v3.subdevices) == len(v2.subdevices) == 7
    assert "online" in v3.plans


def test_thermostat_v3_runtime_keeps_the_schedule():
    from datetime import datetime, timezone

    compiled = _compile_versions(
        "mts200_v4.yaml", {"meross.thermostat": "3"},
        ["Appliance.Control.Thermostat.Mode"])
    assert compiled.errors == []
    runtime = DeviceRuntime("u1", compiled)
    assert runtime.dispatch("Appliance.Control.Thermostat.Schedule", "PUSH", {
        "mon": [[60, 210]]}) > 0
    thermostat = next(
        item for item in runtime.module_runtimes
        if hasattr(item, "calendar_events"))
    start = datetime(2026, 1, 5, tzinfo=timezone.utc)
    events = thermostat.calendar_events(start, start.replace(hour=23))
    assert events[0].summary == "21 °C"


def test_hub_v3_runtime_discovers_subdevices():
    compiled = _compile_versions(
        "msh300_v4.yaml", {"meross.hub": "3"},
        ["Appliance.System.Online"])
    assert compiled.errors == []
    runtime = DeviceRuntime("h1", compiled)
    runtime.dispatch(
        "Appliance.Hub.Sensor.All", "PUSH",
        {"all": [{"id": "sub1", "ms100": {}},
                 {"id": "unknown", "notATemplate": {}}]})
    assert "sub1" in runtime.subdevices
    assert "unknown" not in runtime.subdevices


def test_consumption_capabilities_follow_meross_lan():
    consumptionx = DEFAULT_CAPABILITIES.find(
        "meross.cap.energy.consumptionx", "^2")
    assert consumptionx is not None
    payload = consumptionx.payloads["Appliance.Control.ConsumptionX"]
    assert set(payload["fields"]["consumptionx"]["items"]["fields"]) == {
        "date", "time", "value"}
    assert consumptionx.parse({"consumptionx": [
        {"date": "2023-02-09", "time": 1, "value": 10},
        {"date": "2023-02-10", "time": 2, "value": 20},
    ]}) == {"consumption": 20}

    consumptionh = DEFAULT_CAPABILITIES.find(
        "meross.cap.energy.consumptionh", "^2")
    assert consumptionh is not None
    payload = consumptionh.payloads["Appliance.Control.ConsumptionH"]
    assert set(payload["fields"]) == {"channel", "total", "data"}
    assert consumptionh.parse({
        "channel": 1, "total": 958,
        "data": [{"timestamp": 1721548740, "value": 0}],
    }) == {"consumption": 958}


def test_garage_config_v2_follows_meross_lan():
    capability = DEFAULT_CAPABILITIES.find(
        "meross.cap.garage.config", "^2")
    assert capability is not None
    payload = capability.payloads["Appliance.GarageDoor.MultipleConfig"]
    fields = payload["fields"]["config"]["items"]["fields"]
    assert {"doorEnable", "signalOpen", "signalClose",
            "buzzerEnable"} <= set(fields)
    assert capability.state["select_path"] == "config"
    assert capability.commands["set_buzzer"]["payload"] == {
        "config": [{"channel": "$channel", "buzzerEnable": "$value"}]}


def test_mts300_v3_schedule_uses_the_family_scale():
    from datetime import datetime, timezone

    compiled = _compile_versions(
        "mts300_v4.yaml", {"meross.thermostat": "3"},
        ["Appliance.Control.Thermostat.Mode"])
    assert compiled.errors == []
    runtime = DeviceRuntime("u1", compiled)
    assert runtime.dispatch(
        "Appliance.Control.Thermostat.ScheduleB", "PUSH", {
            "mon": [[60, 2100]]}) > 0
    thermostat = next(
        item for item in runtime.module_runtimes
        if hasattr(item, "calendar_events"))
    start = datetime(2026, 1, 5, tzinfo=timezone.utc)
    events = thermostat.calendar_events(start, start.replace(hour=23))
    assert events[0].summary == "21 °C"


def test_consumptionx_runtime_selects_the_latest_day():
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup, EntityModuleDefinition,
        EntityModuleRegistry, EntityTemplate, FieldBinding,
    )

    module = EntityModuleDefinition(
        name="test.consumption", version="1", min_engine=">=3.3",
        entities=(EntityTemplate(
            key="consumption", platform="sensor",
            state=(FieldBinding("consumption", "consumption", "value"),)),),
        composes=(CapabilityGroup("consumption", (CapabilityCandidate(
            "meross.cap.energy.consumptionx", "^2", 10),)),),
    )
    data = {
        "schema_version": 4,
        "profile": {"id": "test.consumption", "version": "1",
                    "requires_engine": ">=3.3"},
        "match": {"type": ["test"]},
        "entities": [{"key": "consumption", "platform": "sensor",
                      "channel": 0}],
        "modules": [{"name": "test.consumption", "version": "1",
                     "options": {}}],
    }
    compiled = compile_profile_v4(
        ProfileMeta(id="test.consumption", version="1", source="test",
                    digest=None, requires_engine=">=3.3", data=data),
        ["Appliance.Control.ConsumptionX"],
        entity_modules=EntityModuleRegistry([module]))
    assert compiled.errors == []
    runtime = DeviceRuntime("u1", compiled)
    assert runtime.dispatch("Appliance.Control.ConsumptionX", "PUSH", {
        "consumptionx": [
            {"date": "2023-02-10", "time": 20, "value": 20},
            {"date": "2023-02-09", "time": 10, "value": 10},
        ],
    }) > 0
    assert runtime.entities["consumption"].values["value"] == 20


def test_activated_slim_profile_compiles_with_plans():
    data = yaml.safe_load(
        (PROFILES / "mss110_v4s.yaml").read_text(encoding="utf-8"))
    compiled = compile_profile(ProfileMeta(
        id=data["profile"]["id"], version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data),
        ["Appliance.Control.ToggleX"])
    assert compiled.errors == []
    assert "switch" in compiled.plans
    assert compiled.entities["switch"].capabilities


UID_PAIRS = (
    "garage", "mrs100", "msh300", "msl610", "mss110",
    "mss305", "mss310", "mts200", "mts300",
)


def test_frozen_uid_is_independent_of_profile_variant():
    for stem in UID_PAIRS:
        v4_data = yaml.safe_load((PROFILES / f"{stem}_v4.yaml").read_text())
        v4s_data = yaml.safe_load((PROFILES / f"{stem}_v4s.yaml").read_text())
        v4 = _compile(f"{stem}_v4.yaml", None)
        v4s = _compile(f"{stem}_v4s.yaml", None)
        assert v4.errors == []
        assert v4s.errors == []
        assert {key: entity.uid for key, entity in v4.entities.items()} == {
            key: entity.uid for key, entity in v4s.entities.items()}
        for entity in v4.entities.values():
            assert entity.uid.startswith(f"{entity.platform}:{entity.key}")
            assert "meross." not in entity.uid
            assert "energy:" not in entity.uid
        for template in v4.subdevices + v4s.subdevices:
            assert template.uid.startswith("subdevice:")


def test_compiled_profile_exposes_exception_records():
    from profile_engine.models import CompiledProfile

    compiled = CompiledProfile("test", "1", 4)
    assert compiled.exceptions == ()
    # Ability split (A2-full): a legacy construction without abilities falls
    # back to the raw snapshot and is never None after __post_init__.
    assert compiled.abilities == ()
    assert compiled.effective_abilities == ()
    assert compiled.abilities_unknown is False


def test_compiled_profile_effective_abilities_fallback():
    from profile_engine.models import CompiledProfile

    raw_only = CompiledProfile(
        profile_id="test", version="1", schema_version=4,
        abilities=("Appliance.Control.ToggleX",))
    assert raw_only.effective_abilities == raw_only.abilities
    assert raw_only.abilities_unknown is False

    # Manual constructions keep their input types and may set the flag
    # independently; __post_init__ does not infer device facts.
    manual = CompiledProfile(
        profile_id="test", version="1", schema_version=4,
        abilities=["A"], abilities_unknown=True)
    assert isinstance(manual.abilities, list)
    assert isinstance(manual.effective_abilities, list)
    assert manual.effective_abilities == ["A"]
    assert manual.abilities_unknown is True

    # An explicit empty effective set stays empty (no fallback): exceptions
    # may legitimately discard every ability.
    emptied = CompiledProfile(
        profile_id="test", version="1", schema_version=4,
        abilities=("Appliance.Control.ToggleX",), effective_abilities=(),
        abilities_unknown=True)
    assert emptied.effective_abilities == ()
    assert emptied.abilities_unknown is True


def test_legacy_none_and_empty_filter_alike_but_flag_differs():
    namespace = "Appliance.Control.ToggleX"
    requires = {"abilities": [namespace]}
    data = {
        "schema_version": 2,
        "profile": {"id": "test.legacy-abilities", "version": "1"},
        "match": {"type": ["mss310"]},
        "payloads": {
            namespace: {
                "methods": ["GETACK", "PUSH"],
                "fields": {
                    "channel": {"type": "integer"},
                    "onoff": {"type": "integer"},
                },
                "requires": requires,
            },
        },
        "entities": [{
            "key": "optional",
            "platform": "switch",
            "channel": 0,
            "state": {
                "namespace": namespace,
                "channel": "$channel",
                "fields": {"onoff": "onoff"},
            },
            "commands": {
                "turn_on": {
                    "namespace": namespace,
                    "payload": {"channel": "$channel", "onoff": 1},
                },
            },
            "requires": requires,
        }],
    }

    def meta():
        return ProfileMeta(
            id="test.legacy-abilities", version="1", source="test",
            digest=None, requires_engine=None, data=data)

    without = compile_profile(meta())
    empty = compile_profile(meta(), [])
    known = compile_profile(meta(), [namespace])

    assert without.entities == empty.entities == {}
    assert without.namespaces == empty.namespaces == {}
    assert without.errors == empty.errors == []
    assert without.abilities == empty.abilities == ()
    assert without.effective_abilities == empty.effective_abilities == ()
    assert without.abilities_unknown is True
    assert empty.abilities_unknown is False
    assert known.abilities_unknown is False
    assert set(known.entities) == {"optional"}
    assert set(known.namespaces) == {namespace}


def test_module_runtime_context_uses_effective_abilities_and_preserves_flag():
    from profile_engine.models import CompiledProfile
    from profile_engine.modules import ModuleDefinition

    seen = {}

    def runtime_fn(context, options):
        seen["context"] = context
        return object()

    module = ModuleDefinition(
        name="test.module",
        version="1",
        min_engine=">=2.8.0",
        runtime_fn=runtime_fn,
    )
    compiled = CompiledProfile(
        profile_id="test.module", version="1", schema_version=2,
        abilities=("Appliance.Control.ToggleX",),
        effective_abilities=(
            "Appliance.Control.ToggleX", "Appliance.Control.ElectricityX"),
        abilities_unknown=True,
        module_behaviors=((module, {}),),
    )

    runtime = DeviceRuntime("u1", compiled)

    assert runtime.errors == []
    context = seen["context"]
    assert context.abilities == compiled.effective_abilities
    assert context.abilities != compiled.abilities
    assert context.compiled is compiled
    assert context.compiled.abilities == ("Appliance.Control.ToggleX",)
    assert context.compiled.abilities_unknown is True


def test_no_test_masks_uid_in_parity_normalisation():
    import re
    from pathlib import Path
    pattern = re.compile(r'for field in \([^)]*"uid"')
    offenders = []
    for path in Path(__file__).parent.glob("test_*.py"):
        if pattern.search(path.read_text(encoding="utf-8")):
            offenders.append(path.name)
    assert offenders == []
