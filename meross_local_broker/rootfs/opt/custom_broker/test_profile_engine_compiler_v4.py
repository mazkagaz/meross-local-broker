"""Tests for the schema 4 pilot compiler in the shared engine."""
import pytest
from profile_engine import ProfileMeta, compile_profile
from profile_engine.entity_modules import CapabilityCandidate


def _profile():
    return ProfileMeta(
        id="meross.mss310",
        version="1",
        source="test",
        digest=None,
        requires_engine=">=3.0",
        data={
            "schema_version": 4,
            "profile": {
                "id": "meross.mss310",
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
        },
    )


def test_schema4_compiles_toggle_entity():
    compiled = compile_profile(_profile(), ["Appliance.Control.ToggleX"])

    assert compiled.errors == []
    entity = compiled.entities["switch"]
    assert entity.state.namespace == "Appliance.Control.ToggleX"
    assert entity.state.fields["onoff"].path == "togglex[0].onoff"
    assert entity.commands["turn_on"].payload["togglex"]["onoff"] == 1


def test_schema4_requires_ability():
    compiled = compile_profile(_profile(), [])

    assert compiled.entities == {}
    assert any("no capability selected" in error for error in compiled.errors)


def test_m3_light_builder_compiles_light_and_movement():
    import yaml
    from pathlib import Path
    from profile_engine import ProfileMeta, compile_profile

    root = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "m3"
    data = yaml.safe_load((root / "msl610_v4.yaml").read_text(encoding="utf-8"))
    compiled = compile_profile(ProfileMeta(
        id=data["profile"]["id"], version="1", source="test",
        digest=None, requires_engine=data["profile"]["requires_engine"],
        data=data), ["Appliance.Control.Light", "Appliance.Control.ToggleX"])
    assert compiled.errors == []
    light = compiled.entities["light"]
    assert light.state.fields["brightness"].path == "light.luminance"
    assert light.movement.fields["onoff"].path == "onoff"


def test_m3_family_builder_compiles_without_abilities():
    from profile_engine import ProfileMeta, compile_profile

    data = {
        "schema_version": 4,
        "profile": {"id": "test.light", "version": "1",
                    "requires_engine": ">=3.2"},
        "match": {"type": ["msl610"]},
        "payloads": {
            "Appliance.Control.Light": {
                "x-allow-overlap": "Legacy v4 fixture.",
                "methods": ["SET", "SETACK", "PUSH"],
                "content": "control", "fields": {}},
            "Appliance.Control.ToggleX": {
                "x-allow-overlap": "Legacy v4 fixture.",
                "methods": ["SET", "SETACK", "PUSH"],
                "content": "control", "fields": {}},
        },
        "entities": [{"key": "light", "platform": "light", "channel": 0}],
        "modules": [{"name": "meross.light", "version": "2",
                     "options": {"entity": "light"}}],
    }
    compiled = compile_profile(ProfileMeta(
        id="test.light", version="1", source="test", digest=None,
        requires_engine=">=3.2", data=data), [])
    assert compiled.errors == []
    assert "light" in compiled.entities


def _options_profile(options):
    return ProfileMeta(
        id="test.options", version="1", source="test", digest=None,
        requires_engine=">=3.3",
        data={
            "schema_version": 4,
            "profile": {"id": "test.options", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{"name": "test.module", "version": "1",
                         "options": options}],
        },
    )


def _options_module(candidates, options_schema=None):
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup, EntityModuleDefinition,
        EntityTemplate, FieldBinding,
    )
    return EntityModuleDefinition(
        name="test.module", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(
            key="switch", platform="switch", expose_capabilities=True,
            state=(FieldBinding("group", "value", "value"),)),),
        composes=(CapabilityGroup("group", tuple(candidates)),),
        options_schema=options_schema or {"type": "object"},
    )


def _options_capability(name, priority=10, options_schema=None):
    from profile_engine.capabilities import CapabilityDefinition
    return CapabilityDefinition(
        name=name, version="1.0.0", priority=priority,
        fields={"value": {"type": "number"}},
        state={"namespace": "test.ns", "fields": {"value": "value"}},
        options_schema=options_schema or {"type": "object"},
    )


def _compile_options(module, options, capabilities):
    from profile_engine.capabilities import CapabilityRegistry
    from profile_engine.entity_modules import EntityModuleRegistry
    from profile_engine.compiler_v4 import compile_profile_v4
    return compile_profile_v4(
        _options_profile(options), None,
        capabilities=CapabilityRegistry(capabilities),
        entity_modules=EntityModuleRegistry([module]))


def test_module_options_are_validated_against_the_schema():
    module = _options_module(
        [CapabilityCandidate("test.cap.a", "^1", 10)],
        {"type": "object", "additionalProperties": False,
         "properties": {"entity": {"type": "string"}}})
    compiled = _compile_options(
        module, {"unknown": True}, [_options_capability("test.cap.a")])
    assert any("options" in error and "unknown" in error
               for error in compiled.errors)


def test_capability_options_are_validated_against_the_schema():
    module = _options_module(
        [CapabilityCandidate("test.cap.a", "^1", 10)],
        {"type": "object", "additionalProperties": True})
    compiled = _compile_options(
        module,
        {"capabilities": {"group": {"options": {"unknown": True}}}},
        [_options_capability(
            "test.cap.a",
            options_schema={"type": "object", "additionalProperties": False})])
    assert any("test.cap.a" in error and "unknown" in error
               for error in compiled.errors)


def test_select_must_belong_to_the_group():
    module = _options_module(
        [CapabilityCandidate("test.cap.a", "^1", 10)],
        {"type": "object", "additionalProperties": True})
    compiled = _compile_options(
        module,
        {"capabilities": {"group": {"select": "test.cap.missing"}}},
        [_options_capability("test.cap.a")])
    assert any("select" in error and "test.cap.missing" in error
               for error in compiled.errors)


def test_equal_effective_priorities_are_rejected():
    module = _options_module([
        CapabilityCandidate("test.cap.a", "^1", 10),
        CapabilityCandidate("test.cap.b", "^1", 10),
    ], {"type": "object", "additionalProperties": True})
    compiled = _compile_options(
        module, {}, [
            _options_capability("test.cap.a", priority=10),
            _options_capability("test.cap.b", priority=10),
        ])
    assert any("priority" in error and "tie" in error
               for error in compiled.errors)


def test_profile_priority_changes_the_selected_capability():
    module = _options_module([
        CapabilityCandidate("test.cap.a", "^1", 10),
        CapabilityCandidate("test.cap.b", "^1", 20),
    ], {"type": "object", "additionalProperties": True})
    compiled = _compile_options(
        module,
        {"capabilities": {"group": {"priority": 20}}},
        [_options_capability("test.cap.a", priority=30),
         _options_capability("test.cap.b", priority=10)])
    assert compiled.errors == []
    assert compiled.entities["switch"].capabilities is not None


def _builder_profile(entities):
    return ProfileMeta(
        id="test.builder", version="1", source="test", digest=None,
        requires_engine=">=3.3",
        data={
            "schema_version": 4,
            "profile": {"id": "test.builder", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{"name": "test.builder", "version": "1",
                         "options": {}}],
        },
    ), entities


def _builder_module(entities):
    from profile_engine.entity_modules import (
        EntityModuleDefinition, EntityTemplate, ModuleBuild,
    )
    return EntityModuleDefinition(
        name="test.builder", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(key="switch", platform="switch"),),
        builder=lambda context: ModuleBuild(entities=tuple(entities)),
    )


def _compile_builder(module):
    from profile_engine.capabilities import CapabilityRegistry
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import EntityModuleRegistry
    profile, _ = _builder_profile([])
    return compile_profile_v4(
        profile, None, capabilities=CapabilityRegistry(),
        entity_modules=EntityModuleRegistry([module]))


def test_builder_cannot_create_an_undeclared_entity():
    compiled = _compile_builder(_builder_module([{
        "key": "rogue", "platform": "switch",
        "state": {"namespace": "test.ns", "fields": {}},
    }]))
    assert any("undeclared" in error for error in compiled.errors)
    assert compiled.entities == {}


def test_builder_creates_a_plan_for_a_declared_entity():
    compiled = _compile_builder(_builder_module([{
        "key": "switch", "platform": "switch",
        "state": {"namespace": "test.ns", "fields": {"value": "value"}},
    }]))
    assert compiled.errors == []
    assert "switch" in compiled.entities
    assert "switch" in compiled.plans


def test_energy_outputs_are_plans():
    import yaml
    from pathlib import Path
    from profile_engine import ProfileMeta, compile_profile

    root = Path(__file__).resolve().parent / "device_profiles"
    data = yaml.safe_load((root / "mss310_v4.yaml").read_text(encoding="utf-8"))
    compiled = compile_profile(ProfileMeta(
        id=data["profile"]["id"], version="1", source="test",
        digest=None, requires_engine=data["profile"].get("requires_engine"),
        data=data), ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
    assert "energy_total" in compiled.entities
    assert "energy_total" in compiled.plans


def _identity_profile(entities, modules):
    return ProfileMeta(
        id="test.identity", version="1", source="test", digest=None,
        requires_engine=">=3.3",
        data={
            "schema_version": 4,
            "profile": {"id": "test.identity", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
            "entities": entities,
            "modules": modules,
        },
    )


def test_min_engine_is_enforced():
    from profile_engine.entity_modules import (
        EntityModuleDefinition, EntityTemplate, EntityModuleRegistry)
    module = EntityModuleDefinition(
        name="test.future", version="1", min_engine=">=99.0",
        entities=(EntityTemplate(key="switch", platform="switch"),))
    profile = _identity_profile(
        [{"key": "switch", "platform": "switch", "channel": 0}],
        [{"name": "test.future", "version": "1", "options": {}}])
    from profile_engine.compiler_v4 import compile_profile_v4
    compiled = compile_profile_v4(
        profile, None, entity_modules=EntityModuleRegistry([module]))
    assert any("min_engine" in error for error in compiled.errors)


def test_unowned_identity_is_rejected():
    from profile_engine.entity_modules import (
        EntityModuleDefinition, EntityTemplate, EntityModuleRegistry)
    module = EntityModuleDefinition(
        name="test.module", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(key="switch", platform="switch"),))
    profile = _identity_profile(
        [{"key": "switch", "platform": "switch", "channel": 0},
         {"key": "orphan", "platform": "sensor", "channel": 0}],
        [{"name": "test.module", "version": "1", "options": {}}])
    from profile_engine.compiler_v4 import compile_profile_v4
    compiled = compile_profile_v4(
        profile, None, entity_modules=EntityModuleRegistry([module]))
    assert any("unowned identity" in error and "orphan" in error
               for error in compiled.errors)


def test_raw_identity_is_compiled():
    from profile_engine.compiler_v4 import compile_profile_v4
    profile = _identity_profile([{
        "key": "legacy", "platform": "switch", "channel": 0, "raw": True,
        "state": {"namespace": "test.ns", "fields": {"value": "value"}},
    }], [])
    compiled = compile_profile_v4(profile, None)
    assert compiled.errors == []
    assert "legacy" in compiled.entities


def _exception_profile(exception):
    profile = _profile()
    data = dict(profile.data)
    data["exceptions"] = exception
    return ProfileMeta(
        id=profile.id, version=profile.version, source="test",
        digest=None, requires_engine=">=3.0", data=data)


def test_exception_adds_an_ability():
    compiled = compile_profile(
        _exception_profile({"abilities": {"add": [{
            "ability": "Appliance.Control.ToggleX",
            "reason": "observed",
            "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
        }]}}), [])
    assert compiled.errors == []
    assert "switch" in compiled.entities


def test_exception_ignores_an_ability():
    compiled = compile_profile(
        _exception_profile({"abilities": {"ignore": [{
            "ability": "Appliance.Control.ToggleX",
            "reason": "advertised but unusable",
            "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
        }]}}), ["Appliance.Control.ToggleX"])
    assert compiled.entities == {}
    assert any("no capability selected" in error for error in compiled.errors)


def test_module_quirks_are_published_and_attached():
    from profile_engine.entity_modules import (
        EntityModuleDefinition, EntityTemplate, EntityModuleRegistry)
    module = EntityModuleDefinition(
        name="test.quirks", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(key="switch", platform="switch"),),
        quirks=({"name": "garage_door", "version": "1", "entities": ("switch",)},))
    from profile_engine.manifest import build_engine_manifest
    manifest = build_engine_manifest(modules=EntityModuleRegistry([module]))
    entry = next(item for item in manifest["modules"]
                 if item["name"] == "test.quirks")
    assert entry["quirks"] == [{
        "name": "garage_door", "version": "1", "entities": ("switch",)}]


def _namespace_exception_profile(exceptions, payloads=None):
    return ProfileMeta(
        id="test.nsexc", version="1", source="test", digest=None,
        requires_engine=">=3.3",
        data={
            "schema_version": 4,
            "profile": {"id": "test.nsexc", "version": "1",
                        "requires_engine": ">=3.3"},
            "match": {"type": ["test"]},
            "payloads": payloads or {},
            "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
            "modules": [{"name": "test.module", "version": "1",
                         "options": {"entity": "switch"}}],
            "exceptions": exceptions,
        },
    )


def _namespace_module_and_capability(ability="Appliance.Test"):
    from profile_engine.capabilities import CapabilityDefinition
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup, EntityModuleDefinition,
        EntityTemplate, FieldBinding)
    module = EntityModuleDefinition(
        name="test.module", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(
            key="switch", platform="switch", expose_capabilities=True,
            state=(FieldBinding("group", "value", "value"),)),),
        composes=(CapabilityGroup("group", (
            CapabilityCandidate("test.cap.a", "^1", 10),)),),
        options_schema={"type": "object", "additionalProperties": True})
    capability = CapabilityDefinition(
        name="test.cap.a", version="1.0.0", priority=10,
        requires_abilities=(ability,),
        consumes_namespaces=("Appliance.Observed",),
        fields={"value": {"type": "number"}},
        state={"namespace": "Appliance.Observed",
               "fields": {"value": "value"}})
    return module, capability


def test_namespace_observe_registers_minimal_namespace_and_activates_capability():
    from profile_engine.capabilities import CapabilityRegistry
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import EntityModuleRegistry
    module, capability = _namespace_module_and_capability()
    profile = _namespace_exception_profile({
        "namespaces": {"observe": [{
            "namespace": "Appliance.Observed",
            "reason": "PUSHed but not advertised",
            "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
            "activate": "test.cap.a",
        }]}})
    compiled = compile_profile_v4(
        profile, [],
        capabilities=CapabilityRegistry([capability]),
        entity_modules=EntityModuleRegistry([module]))
    assert compiled.errors == []
    assert "Appliance.Observed" in compiled.namespaces
    assert compiled.namespaces["Appliance.Observed"].fields
    assert "switch" in compiled.entities


def test_namespace_ignore_removes_namespace_and_rejects_required_consumer():
    from profile_engine.capabilities import CapabilityRegistry
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import EntityModuleRegistry
    module, capability = _namespace_module_and_capability()
    profile = _namespace_exception_profile({
        "namespaces": {"ignore": [{
            "namespace": "Appliance.Observed",
            "reason": "empty payload",
            "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
        }]}}, {"Appliance.Observed": {
            "methods": ["PUSH"], "fields": {"value": "value"}}})
    compiled = compile_profile_v4(
        profile, ["Appliance.Test"],
        capabilities=CapabilityRegistry([capability]),
        entity_modules=EntityModuleRegistry([module]))
    assert "Appliance.Observed" not in compiled.namespaces
    assert any("ignored namespace" in error for error in compiled.errors)


def _quirk_builder_module(quirk_entities=("switch",)):
    from profile_engine.entity_modules import (
        EntityModuleDefinition, EntityTemplate, ModuleBuild)
    return EntityModuleDefinition(
        name="test.quirks", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(key="switch", platform="switch"),),
        quirks=({"name": "garage_door", "version": "1",
                 "entities": quirk_entities,
                 "params": {"level": 1}},),
        builder=lambda context: ModuleBuild(entities=({
            "key": "switch", "platform": "switch",
            "state": {"namespace": "test.ns",
                      "fields": {"value": "value"}},
        },)),
    )


def _quirk_builder_profile(invocations=None):
    data = {
        "schema_version": 4,
        "profile": {"id": "test.quirks", "version": "1",
                    "requires_engine": ">=3.3"},
        "match": {"type": ["test"]},
        "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
        "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
        "modules": [{"name": "test.quirks", "version": "1",
                     "options": {}}],
    }
    if invocations is not None:
        data["modules"][0]["quirks"] = invocations
    return ProfileMeta(
        id="test.quirks", version="1", source="test", digest=None,
        requires_engine=">=3.3", data=data)


def _compile_quirk_builder(module, profile):
    from profile_engine.capabilities import CapabilityRegistry
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import EntityModuleRegistry
    return compile_profile_v4(
        profile, None, capabilities=CapabilityRegistry(),
        entity_modules=EntityModuleRegistry([module]))


def test_module_quirk_is_inactive_without_profile_invocation():
    compiled = _compile_quirk_builder(
        _quirk_builder_module(), _quirk_builder_profile())
    assert compiled.errors == []
    assert compiled.entities["switch"].quirks == ()


def test_module_quirk_is_active_only_for_invoked_profile_and_target():
    compiled = _compile_quirk_builder(
        _quirk_builder_module(), _quirk_builder_profile([
            {"name": "garage_door", "params": {"level": 2}}]))
    assert compiled.errors == []
    quirks = compiled.entities["switch"].quirks
    assert any(item["name"] == "garage_door"
               and item.get("params", {}).get("level") == 2
               for item in quirks)


def test_module_quirk_rejects_undeclared_entity():
    compiled = _compile_quirk_builder(
        _quirk_builder_module(("rogue",)), _quirk_builder_profile())
    assert any("undeclared" in error for error in compiled.errors)


def test_exception_firmware_range_is_enforced():
    profile = _exception_profile({"abilities": {"add": [{
        "ability": "Appliance.Control.ToggleX",
        "reason": "observed",
        "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
        "firmware": ">=7.6.20 <8.0",
    }]}})
    matching = compile_profile(profile, [], firmware="7.7.0")
    unknown = compile_profile(profile, [], firmware=None)
    mismatching = compile_profile(profile, [], firmware="8.1.0")
    assert "switch" in matching.entities
    assert "switch" not in unknown.entities
    assert "switch" not in mismatching.entities
    assert unknown.exceptions[0]["applied"] is False
    assert mismatching.exceptions[0]["applied"] is False


def test_exception_provenance_is_recorded():
    profile = _exception_profile({"abilities": {"add": [{
        "ability": "Appliance.Control.ToggleX",
        "reason": "observed",
        "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
    }]}})
    compiled = compile_profile(profile, [])
    record = compiled.exceptions[0]
    assert record["kind"] == "ability"
    assert record["target"] == "Appliance.Control.ToggleX"
    assert record["action"] == "add"
    assert record["applied"] is True


def test_profile_compiler_cache_includes_firmware():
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


def test_exception_activates_declared_module_subset():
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
        "entities": [{"key": "switch", "platform": "switch", "channel": 0}],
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


@pytest.mark.parametrize(
    "activate", ["meross.cap.missing", "test.cap.registered"])
def test_capability_activation_records_are_skipped(activate):
    """Capability activate records keep their firmware result, used_by absent."""
    from profile_engine.capabilities import (
        CapabilityDefinition, CapabilityRegistry)
    from profile_engine.compiler_v4 import _apply_module_activations
    from profile_engine.entity_modules import EntityModuleRegistry
    from profile_engine.models import CompiledProfile

    compiled = CompiledProfile(
        profile_id="test", version="1", schema_version=4,
        exceptions=({
            "kind": "ability", "target": "Appliance.Test", "action": "add",
            "activate": activate, "entities": ["ghost"], "applied": True,
            "reason": "firmware match",
        },))
    capabilities = CapabilityRegistry([
        CapabilityDefinition(name="test.cap.registered", version="1")])

    _apply_module_activations(
        {}, EntityModuleRegistry(), compiled, capabilities)

    assert compiled.errors == []
    assert compiled.exceptions[0]["applied"] is True
    assert compiled.exceptions[0]["reason"] == "firmware match"
    assert "used_by" not in compiled.exceptions[0]


def test_exception_activation_rejects_undeclared_module():
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import EntityModuleRegistry
    data = {
        "schema_version": 4,
        "profile": {"id": "test.activate", "version": "1",
                    "requires_engine": ">=3.3"},
        "match": {"type": ["test"]},
        "entities": [],
        "modules": [],
        "exceptions": {"abilities": {"add": [{
            "ability": "Appliance.Test", "reason": "test",
            "evidence": {"kind": "test", "id": "x",
                         "date": "2026-12-13"},
            "activate": "meross.missing", "entities": ["switch"],
        }]}},
    }
    compiled = compile_profile_v4(
        ProfileMeta(id="test.activate", version="1", source="test",
                    digest=None, requires_engine=">=3.3", data=data),
        None, entity_modules=EntityModuleRegistry([]))
    assert any("not declared" in error for error in compiled.errors)


def test_unknown_schema_version_is_rejected():
    data = {"schema_version": 5, "profile": {"id": "test"}}
    compiled = compile_profile(ProfileMeta(
        id="test", version="1", source="test", digest=None,
        requires_engine=None, data=data))
    assert any("unknown schema_version" in error for error in compiled.errors)


def test_schema4_requires_engine_is_mandatory():
    data = dict(_profile().data)
    data["profile"] = dict(data["profile"])
    data["profile"].pop("requires_engine", None)
    compiled = compile_profile(ProfileMeta(
        id="meross.mss310", version="1", source="test", digest=None,
        requires_engine=None, data=data))
    assert any("requires_engine" in error for error in compiled.errors)


def test_schema4_requires_engine_must_be_satisfied():
    data = dict(_profile().data)
    data["profile"] = dict(data["profile"], requires_engine=">=99.0")
    compiled = compile_profile(ProfileMeta(
        id="meross.mss310", version="1", source="test", digest=None,
        requires_engine=">=99.0", data=data))
    assert any("requires_engine" in error for error in compiled.errors)


def test_capability_cannot_consume_an_unknown_namespace():
    from profile_engine.capabilities import CapabilityRegistry
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import EntityModuleRegistry
    module, capability = _namespace_module_and_capability()
    profile = _identity_profile(
        [{"key": "switch", "platform": "switch", "channel": 0}],
        [{"name": "test.module", "version": "1", "options": {}}])
    compiled = compile_profile_v4(
        profile, ["Appliance.Test"],
        capabilities=CapabilityRegistry([capability]),
        entity_modules=EntityModuleRegistry([module]))
    assert any("consumes unknown namespace" in error
               for error in compiled.errors)


MSS_ENTITIES = [
    {"key": "switch", "platform": "switch", "channel": 0},
    {"key": "power", "platform": "sensor", "channel": 0,
     "legacy_classifiers": ["power", "W"]},
    {"key": "voltage", "platform": "sensor", "channel": 0,
     "legacy_classifiers": ["voltage", "V"]},
    {"key": "current", "platform": "sensor", "channel": 0,
     "legacy_classifiers": ["current", "A"]},
    {"key": "consumption", "platform": "sensor", "channel": 0,
     "legacy_classifiers": ["consumption", "kWh"]},
]


def _mss_v4_profile(*, requires_engine=">=3.4.0", optional=True):
    return ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=requires_engine,
        data={
            "schema_version": 4,
            "profile": {
                "id": "meross.mss.v4s", "version": "1",
                "requires_engine": requires_engine,
            },
            "match": {"kind": "device", "type": ["mss"]},
            "entities": MSS_ENTITIES,
            "modules": [
                {
                    "name": "meross.toggle", "version": "3",
                    "options": {
                        "entity": "switch",
                        "capabilities": {
                            "onoff": {
                                "select": "meross.cap.onoff.togglex",
                                "options": {"payload_shape": "object"},
                            },
                        },
                    },
                },
                {
                    "name": "meross.energy", "version": "3",
                    "optional": optional,
                    "options": {
                        "source": "power",
                        "capabilities": {
                            "electricity": {
                                "select": "meross.cap.energy.electricity",
                            },
                        },
                    },
                },
            ],
        },
    )


def _optional_capability(name, ability=None, priority=10):
    from profile_engine.capabilities import CapabilityDefinition
    return CapabilityDefinition(
        name=name, version="1.0.0", priority=priority,
        requires_abilities=(ability,) if ability else (),
        fields={"value": {"type": "number"}},
        state={"namespace": "test.ns", "fields": {"value": "value"}},
        options_schema={"type": "object", "additionalProperties": True},
    )


def _bound_module(name, capability, *, runtime_fn=None, quirks=()):
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup, EntityModuleDefinition,
        EntityTemplate, FieldBinding)
    return EntityModuleDefinition(
        name=name, version="1", min_engine=">=3.0",
        entities=(EntityTemplate(
            key="switch", platform="switch",
            state=(FieldBinding("group", "value", "value"),)),),
        composes=(CapabilityGroup(
            "group", (CapabilityCandidate(capability, "^1", 10),)),),
        options_schema={"type": "object", "additionalProperties": True},
        runtime_fn=runtime_fn,
        quirks=tuple(quirks),
    )


def _compile_custom(modules, capabilities, *, abilities, entities=None,
                    module_entries=None):
    from profile_engine.capabilities import CapabilityRegistry
    from profile_engine.compiler_v4 import compile_profile_v4
    from profile_engine.entity_modules import EntityModuleRegistry
    data = {
        "schema_version": 4,
        "profile": {"id": "test.optional", "version": "1",
                    "requires_engine": ">=3.4.0"},
        "match": {"type": ["test"]},
        "payloads": {"test.ns": {"methods": ["GETACK"], "fields": {}}},
        "entities": entities or [{
            "key": "switch", "platform": "switch", "channel": 0}],
        "modules": module_entries or [
            {"name": module.name, "version": module.version, "options": {}}
            for module in modules
        ],
    }
    return compile_profile_v4(
        ProfileMeta(id="test.optional", version="1", source="test",
                    digest=None, requires_engine=">=3.4.0", data=data),
        abilities,
        capabilities=CapabilityRegistry(capabilities),
        entity_modules=EntityModuleRegistry(modules),
    )


def test_optional_energy_module_active_and_inactive():
    active = compile_profile(
        _mss_v4_profile(),
        ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
    assert active.errors == []
    assert set(active.entities) == {
        "switch", "power", "voltage", "current", "consumption",
        "energy_total", "energy_today", "energy_hour",
    }
    assert active.modules == ("meross.toggle@3", "meross.energy@3")
    assert active.energy is not None

    inactive = compile_profile(
        _mss_v4_profile(), ["Appliance.Control.ToggleX"])
    assert inactive.errors == []
    assert set(inactive.entities) == {"switch"}
    assert inactive.modules == ("meross.toggle@3",)
    assert inactive.energy is None
    assert "Appliance.Control.Electricity" not in inactive.namespaces

    unknown = compile_profile(_mss_v4_profile(), None)
    assert unknown.errors == []
    assert "energy_total" in unknown.entities
    assert unknown.energy is not None


def test_optional_energy_module_disabled_and_selection_errors():
    from copy import deepcopy
    data = deepcopy(_mss_v4_profile().data)
    data["modules"][1]["options"]["capabilities"]["electricity"][
        "enabled"] = False
    disabled = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=data),
        ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
    assert disabled.errors == []
    assert set(disabled.entities) == {"switch"}
    assert disabled.modules == ("meross.toggle@3",)

    data = deepcopy(_mss_v4_profile().data)
    data["modules"][1]["options"]["capabilities"]["electricity"]["select"] = (
        "meross.cap.energy.missing")
    broken = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=data), ["Appliance.Control.ToggleX"])
    assert any("select" in error for error in broken.errors)
    assert set(broken.entities) == {"switch"}


def test_optional_module_all_groups_no_composes_and_ties():
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup, EntityModuleDefinition,
        EntityTemplate, FieldBinding)
    cap_a = _optional_capability("test.cap.a", "Appliance.A")
    cap_b = _optional_capability("test.cap.b", "Appliance.B")
    grouped = EntityModuleDefinition(
        name="test.groups", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(
            key="switch", platform="switch",
            state=(FieldBinding("group", "value", "value"),)),),
        composes=(
            CapabilityGroup("group", (
                CapabilityCandidate("test.cap.a", "^1", 10),)),
            CapabilityGroup("second", (
                CapabilityCandidate("test.cap.b", "^1", 10),)),
        ),
        options_schema={"type": "object", "additionalProperties": True},
    )
    entries = [{"name": "test.groups", "version": "1",
                "optional": True, "options": {}}]
    partial = _compile_custom(
        [grouped], [cap_a, cap_b], abilities=["Appliance.A"],
        module_entries=entries)
    assert partial.errors == []
    assert partial.entities == {}
    assert partial.modules == ()

    complete = _compile_custom(
        [grouped], [cap_a, cap_b], abilities=["Appliance.A", "Appliance.B"],
        module_entries=entries)
    assert complete.errors == []
    assert "switch" in complete.entities

    no_compose = EntityModuleDefinition(
        name="test.nocompose", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(
            key="switch", platform="switch",
            state=(FieldBinding("group", "value", "value"),)),),
        options_schema={"type": "object", "additionalProperties": True},
    )
    compiled = _compile_custom(
        [no_compose], [], abilities=[],
        module_entries=[{"name": "test.nocompose", "version": "1",
                         "optional": True, "options": {}}])
    assert any("capability group 'group' is not selected" in error
               for error in compiled.errors)

    tie = EntityModuleDefinition(
        name="test.tie", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(
            key="switch", platform="switch",
            state=(FieldBinding("group", "value", "value"),)),),
        composes=(CapabilityGroup("group", (
            CapabilityCandidate("test.cap.a", "^1", 10),
            CapabilityCandidate("test.cap.b", "^1", 10),
        )),),
        options_schema={"type": "object", "additionalProperties": True},
    )
    compiled = _compile_custom(
        [tie], [_optional_capability("test.cap.a"),
                _optional_capability("test.cap.b")], abilities=[],
        module_entries=[{"name": "test.tie", "version": "1",
                         "optional": True, "options": {}}])
    assert any("priority tie" in error for error in compiled.errors)
    assert compiled.modules == ()


def test_optional_module_reserved_identity_and_collisions():
    cap_a = _optional_capability("test.cap.a", "Appliance.A")
    cap_b = _optional_capability("test.cap.b", "Appliance.B")
    active = _bound_module("test.active", "test.cap.a")
    inactive = _bound_module("test.inactive", "test.cap.b")
    compiled = _compile_custom(
        [active, inactive], [cap_a, cap_b], abilities=["Appliance.A"],
        module_entries=[
            {"name": "test.inactive", "version": "1",
             "optional": True, "options": {}},
            {"name": "test.active", "version": "1", "options": {}},
        ])
    assert any("collision on entity key 'switch'" in error
               for error in compiled.errors)

    second = _bound_module("test.second", "test.cap.b")
    compiled = _compile_custom(
        [inactive, second], [cap_b], abilities=[],
        module_entries=[
            {"name": "test.inactive", "version": "1",
             "optional": True, "options": {}},
            {"name": "test.second", "version": "1",
             "optional": True, "options": {}},
        ])
    assert any("collision on entity key 'switch'" in error
               for error in compiled.errors)


def test_optional_module_exceptions_and_runtime_registration():
    from copy import deepcopy
    data = deepcopy(_mss_v4_profile().data)
    data["exceptions"] = {"abilities": {"add": [{
        "ability": "Appliance.Test", "reason": "test",
        "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
        "activate": "meross.energy", "entities": ["consumption"],
    }]}}
    compiled = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=data), ["Appliance.Control.ToggleX"])
    assert any("entity 'consumption' is not active" in error
               for error in compiled.errors)
    assert compiled.exceptions[0]["reason"] == "entity not active"
    assert compiled.exceptions[0]["applied"] is False

    data = deepcopy(_mss_v4_profile().data)
    data["exceptions"] = {"abilities": {"add": [{
        "ability": "Appliance.Control.Electricity", "reason": "test",
        "evidence": {"kind": "test", "id": "x", "date": "2026-12-13"},
    }]}}
    compiled = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=data), ["Appliance.Control.ToggleX"])
    assert compiled.errors == []
    assert "energy_total" in compiled.entities

    cap = _optional_capability("test.cap.a", "Appliance.A")
    runtime_module = _bound_module(
        "test.runtime", "test.cap.a",
        runtime_fn=lambda context, options: object())
    entries = [{"name": "test.runtime", "version": "1",
                "optional": True, "options": {}}]
    inactive = _compile_custom(
        [runtime_module], [cap], abilities=[], module_entries=entries)
    assert inactive.errors == []
    assert inactive.modules == ()
    assert inactive.module_behaviors == ()
    active = _compile_custom(
        [runtime_module], [cap], abilities=["Appliance.A"],
        module_entries=entries)
    assert active.errors == []
    assert active.modules == ("test.runtime@1",)
    assert len(active.module_behaviors) == 1


def test_optional_module_validation_and_guard():
    from profile_engine.entity_modules import (
        EntityModuleDefinition, EntityTemplate, ModuleBuild)
    from copy import deepcopy
    builder = EntityModuleDefinition(
        name="test.builder", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(key="switch", platform="switch"),),
        builder=lambda context: ModuleBuild())
    compiled = _compile_custom(
        [builder], [], abilities=[],
        module_entries=[{"name": "test.builder", "version": "1",
                         "optional": True, "options": {}}])
    assert any("optional is not supported for this module" in error
               for error in compiled.errors)

    legacy = EntityModuleDefinition(
        name="test.legacy", version="1", min_engine=">=3.0",
        entities=(EntityTemplate(key="switch", platform="switch"),),
        composes=(), options_schema={
            "type": "object", "additionalProperties": True})
    compiled = _compile_custom(
        [legacy], [], abilities=[],
        module_entries=[{"name": "test.legacy", "version": "1",
                         "optional": True, "options": {}}])
    assert any("optional is not supported for this module" in error
               for error in compiled.errors)

    data = deepcopy(_mss_v4_profile().data)
    data["modules"][1]["optional"] = "yes"
    compiled = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=data), ["Appliance.Control.ToggleX"])
    assert any("optional must be a boolean" in error
               for error in compiled.errors)

    for value in (True, False):
        profile = _mss_v4_profile(requires_engine=">=3.3", optional=value)
        compiled = compile_profile(profile, ["Appliance.Control.ToggleX"])
        assert any("optional modules require requires_engine >=3.4.0"
                   in error for error in compiled.errors)


def test_optional_module_quirks_and_energy_inactive_skip():
    from profile_engine.entity_modules import (
        EntityModuleDefinition, EntityTemplate, FieldBinding)
    cap = _optional_capability("test.cap.a", "Appliance.A")
    module = _bound_module(
        "test.quirks", "test.cap.a",
        quirks=({"name": "garage_door", "version": "1",
                 "entities": ("switch",)},))
    entries = [{
        "name": "test.quirks", "version": "1", "optional": True,
        "options": {}, "quirks": [{"name": "garage_door", "params": {}}],
    }]
    inactive = _compile_custom(
        [module], [cap], abilities=[], module_entries=entries)
    assert inactive.errors == []
    active = _compile_custom(
        [module], [cap], abilities=["Appliance.A"], module_entries=entries)
    assert active.entities["switch"].quirks[0]["name"] == "garage_door"

    from copy import deepcopy
    data = deepcopy(_mss_v4_profile().data)
    data["modules"] = [data["modules"][1]]
    data["entities"] = [
        entity for entity in data["entities"] if entity["key"] != "switch"]
    energy = compile_profile(ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest=None,
        requires_engine=">=3.4.0", data=data), ["Appliance.Control.ToggleX"])
    assert energy.errors == []
    assert energy.entities == {}
    assert energy.energy is None
    assert energy.modules == ()


def test_profile_compiler_preserves_none_and_distinguishes_cache():
    from copy import deepcopy
    from profile_engine.compiler import ProfileCompiler
    data = deepcopy(_mss_v4_profile().data)
    data["modules"] = [data["modules"][1]]
    data["entities"] = [
        entity for entity in data["entities"] if entity["key"] != "switch"]
    profile = ProfileMeta(
        id="meross.mss.v4s", version="1", source="test", digest="h",
        requires_engine=">=3.4.0", data=data)
    compiler = ProfileCompiler()
    unknown = compiler.compile(profile, None)
    empty = compiler.compile(profile, [])
    assert unknown.errors == []
    assert empty.errors == []
    assert "energy_total" in unknown.entities
    assert empty.entities == {}
    assert unknown is not empty
    assert compiler.cache_size == 2


def test_raw_and_effective_abilities_split_on_exception_add():
    from copy import deepcopy

    data = deepcopy(_profile().data)
    data["exceptions"] = {"abilities": {"add": [{
        "ability": "Appliance.Control.ElectricityX", "reason": "fixture"}]}}
    profile = ProfileMeta(
        id="meross.mss310", version="1", source="test", digest=None,
        requires_engine=">=3.0", data=data)

    compiled = compile_profile(profile, ["Appliance.Control.ToggleX"])

    # Raw snapshot frozen at compile start, effective set after the exception.
    assert compiled.abilities == ("Appliance.Control.ToggleX",)
    assert compiled.effective_abilities == (
        "Appliance.Control.ElectricityX", "Appliance.Control.ToggleX")
    assert compiled.abilities_unknown is False


def test_effective_abilities_reflect_exception_ignore():
    from copy import deepcopy

    data = deepcopy(_profile().data)
    data["exceptions"] = {"abilities": {"ignore": [{
        "ability": "Appliance.Control.ToggleX", "reason": "fixture"}]}}
    profile = ProfileMeta(
        id="meross.mss310", version="1", source="test", digest=None,
        requires_engine=">=3.0", data=data)

    compiled = compile_profile(profile, ["Appliance.Control.ToggleX"])

    assert compiled.abilities == ("Appliance.Control.ToggleX",)
    # Explicit empty effective set: no fallback to the raw snapshot.
    assert compiled.effective_abilities == ()


def test_abilities_unknown_flag_is_stored():
    compiled = compile_profile(_profile(), None)

    assert compiled.abilities == ()
    assert compiled.abilities_unknown is True
    assert compiled.effective_abilities == ()
