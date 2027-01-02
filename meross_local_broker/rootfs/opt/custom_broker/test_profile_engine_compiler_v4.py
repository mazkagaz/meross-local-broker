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


def _optional_capability(name, ability=None, priority=10, *,
                         consumes_namespaces=(), options_schema=None):
    from profile_engine.capabilities import CapabilityDefinition
    return CapabilityDefinition(
        name=name, version="1.0.0", priority=priority,
        requires_abilities=(ability,) if ability else (),
        consumes_namespaces=tuple(consumes_namespaces),
        fields={"value": {"type": "number"}},
        state={"namespace": "test.ns", "fields": {"value": "value"}},
        options_schema=(options_schema if options_schema is not None else {
            "type": "object", "additionalProperties": True}),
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
                    module_entries=None, exceptions=None, firmware=None):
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
    if exceptions is not None:
        data["exceptions"] = exceptions
    return compile_profile_v4(
        ProfileMeta(id="test.optional", version="1", source="test",
                    digest=None, requires_engine=">=3.4.0", data=data),
        abilities,
        capabilities=CapabilityRegistry(capabilities),
        entity_modules=EntityModuleRegistry(modules),
        firmware=firmware,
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


def _compile_exception_document(exceptions, *, firmware=None, abilities=(),
                                requires_engine=">=3.4.0"):
    data = {
        "schema_version": 4,
        "profile": {
            "id": "test.exceptions", "version": "1",
            "requires_engine": requires_engine,
        },
        "match": {"type": ["test"]},
        "entities": [],
        "modules": [],
        "exceptions": exceptions,
    }
    return compile_profile(
        ProfileMeta(
            id="test.exceptions", version="1", source="test", digest=None,
            requires_engine=requires_engine, data=data),
        abilities, firmware=firmware)


@pytest.mark.parametrize(
    "spec", [None, "", "*", " * ", " \t\n\r\v\f"])
@pytest.mark.parametrize("firmware", [None, "7.7.0", "malformed"])
def test_firmware_absent_constraint_matches_without_reading_device(
        spec, firmware):
    compiled = _compile_exception_document(
        {"abilities": {"add": [{
            "ability": "Appliance.A", "firmware": spec}]}},
        firmware=firmware)

    assert compiled.errors == []
    assert compiled.effective_abilities == ("Appliance.A",)
    assert compiled.exceptions[0]["applied"] is True


@pytest.mark.parametrize(
    ("spec", "firmware", "applied"),
    [
        (">=7.6.20", "7.6.20", True),
        (">=7.6.20", "7.6.19", False),
        ("<=7.6.20", "7.6.20", True),
        ("<=7.6.20", "7.6.21", False),
        ("==7.7.0", "7.7.0", True),
        ("==7.7.0", "7.7.1", False),
        (">7.6.20", "7.6.21", True),
        (">7.6.20", "7.6.20", False),
        ("<8.0", "7.7.0", True),
        ("<8.0", "8.0", False),
        ("7.7.0", "7.7.0", True),
        ("7.7.0", "7.7.1", False),
        (">=7.6.20 <8.0", "7.7.0", True),
        (">=7.6.20\t<8.0", "7.7.0", True),
        (">=7.6.20 <8.0", "8.1.0", False),
        (">=8.0 <7.0", "8.0", False),
    ],
)
def test_firmware_operators_boundaries_and_conjunction(
        spec, firmware, applied):
    compiled = _compile_exception_document(
        {"abilities": {"add": [{
            "ability": "Appliance.A", "firmware": spec}]}},
        firmware=firmware)

    assert compiled.errors == []
    assert compiled.exceptions[0]["applied"] is applied
    assert ("Appliance.A" in compiled.effective_abilities) is applied


@pytest.mark.parametrize(
    ("spec", "firmware"),
    [
        ("123", "123"),
        ("1!2.0", "1!2.0"),
        ("1.0+local", "1.0+local"),
        ("1.0rc1", "1.0rc1"),
    ],
)
def test_firmware_accepts_packaging_version_forms(spec, firmware):
    compiled = _compile_exception_document(
        {"abilities": {"add": [{
            "ability": "Appliance.A", "firmware": spec}]}},
        firmware=firmware)

    assert compiled.errors == []
    assert compiled.exceptions[0]["applied"] is True
    assert compiled.effective_abilities == ("Appliance.A",)


@pytest.mark.parametrize(
    "spec",
    [
        123,
        ["7.7.0"],
        True,
        "\u00a0",
        "1.0\u00a0",
        "1.0\u2003",
        ">=7.6.20\u00a0 <8.0",
        "garbage",
        ">=7.6.20 trailing-garbage",
        ">= 7.6.20",
        ">=",
        "7..7",
        "v1.0",
        "=7.7.0",
        "=",
        ">=7.6.20\u00a0<8.0",
    ],
)
def test_firmware_invalid_constraint_is_stable_and_fail_closed(spec):
    compiled = _compile_exception_document(
        {"abilities": {"add": [{
            "ability": "Appliance.A", "firmware": spec}]}},
        firmware="7.7.0")

    assert compiled.errors == [
        "exceptions.abilities.add[0].firmware: invalid firmware constraint"]
    assert str(spec) not in compiled.errors[0]
    assert "7.7.0" not in compiled.errors[0]
    assert compiled.exceptions[0]["applied"] is False
    assert compiled.effective_abilities == ()


def test_firmware_invalid_spec_is_an_error_even_without_device_firmware():
    compiled = _compile_exception_document(
        {"abilities": {"add": [{
            "ability": "Appliance.A", "firmware": "garbage"}]}},
        firmware=None)

    assert compiled.errors == [
        "exceptions.abilities.add[0].firmware: invalid firmware constraint"]
    assert compiled.exceptions[0]["applied"] is False


@pytest.mark.parametrize("firmware", [None, "malformed"])
def test_firmware_valid_spec_with_bad_device_is_not_a_profile_error(firmware):
    compiled = _compile_exception_document(
        {"abilities": {"add": [{
            "ability": "Appliance.A", "firmware": ">=7.6.20"}]}},
        firmware=firmware)

    assert compiled.errors == []
    assert compiled.exceptions[0]["applied"] is False
    assert compiled.effective_abilities == ()


def test_firmware_structure_precedes_spec_and_preserves_yaml_index():
    compiled = _compile_exception_document(
        {"abilities": {"add": [
            {"firmware": "garbage"},
            {"ability": 123, "firmware": "garbage"},
            {"ability": "Appliance.Valid", "firmware": "garbage"},
        ]}},
        firmware="7.7.0")

    assert compiled.errors == [
        "exceptions.abilities.add: ability is required",
        "exceptions.abilities.add: ability is required",
        "exceptions.abilities.add[2].firmware: invalid firmware constraint",
    ]
    assert len(compiled.exceptions) == 1
    assert compiled.exceptions[0]["target"] == "Appliance.Valid"
    assert compiled.exceptions[0]["applied"] is False


def test_firmware_error_order_follows_actions_then_yaml_order():
    compiled = _compile_exception_document(
        {
            "namespaces": {
                "ignore": [{"namespace": "N", "firmware": "bad-ns-ignore"}],
                "observe": [{"namespace": "O", "firmware": "bad-ns-observe"}],
            },
            "abilities": {
                "ignore": [{"ability": "I", "firmware": "bad-ab-ignore"}],
                "add": [{"ability": "A", "firmware": "bad-ab-add"}],
            },
        },
        firmware="7.7.0")

    assert compiled.errors == [
        "exceptions.abilities.add[0].firmware: invalid firmware constraint",
        "exceptions.abilities.ignore[0].firmware: invalid firmware constraint",
        "exceptions.namespaces.observe[0].firmware: invalid firmware constraint",
        "exceptions.namespaces.ignore[0].firmware: invalid firmware constraint",
    ]
    assert [(item["kind"], item["action"])
            for item in compiled.exceptions] == [
        ("ability", "add"), ("ability", "ignore"),
        ("namespace", "observe"), ("namespace", "ignore"),
    ]
    assert all(item["applied"] is False for item in compiled.exceptions)
    assert all("bad-" not in error for error in compiled.errors)


@pytest.mark.parametrize(
    ("section", "action", "target_key", "target", "path"),
    [
        ("abilities", "add", "ability", "Appliance.Add",
         "exceptions.abilities.add[0].firmware"),
        ("abilities", "ignore", "ability", "Appliance.Ignore",
         "exceptions.abilities.ignore[0].firmware"),
        ("namespaces", "observe", "namespace", "test.observed",
         "exceptions.namespaces.observe[0].firmware"),
        ("namespaces", "ignore", "namespace", "test.ignored",
         "exceptions.namespaces.ignore[0].firmware"),
    ],
)
@pytest.mark.parametrize(
    "spec",
    ["garbage", "1.0\u00a0", "1.0\u2003", ">=7.6.20\u00a0 <8.0"])
def test_firmware_invalid_constraint_on_all_four_actions(
        section, action, target_key, target, path, spec):
    entry = {target_key: target, "firmware": spec}
    if action == "observe":
        entry["activate"] = "test.cap"
    compiled = _compile_exception_document(
        {section: {action: [entry]}},
        abilities=("Appliance.Ignore",), firmware="7.7.0")

    assert compiled.errors == [f"{path}: invalid firmware constraint"]
    assert compiled.exceptions[0]["applied"] is False
    assert str(spec) not in compiled.errors[0]
    if action == "add":
        assert "Appliance.Add" not in compiled.effective_abilities
    elif action == "ignore":
        assert "Appliance.Ignore" in compiled.effective_abilities
    elif action == "observe":
        assert "test.observed" not in compiled.namespaces


def test_firmware_grammar_does_not_change_engine_requirement_grammar():
    from profile_engine.compiler_v4 import (
        _optional_requires_engine_ok)
    from profile_engine.registry import (
        engine_satisfies)

    assert engine_satisfies(">= 3.4.0") is True
    assert _optional_requires_engine_ok(">= 3.4.0") is True
    assert engine_satisfies("> =3.4.0") is False
    assert _optional_requires_engine_ok("> =3.4.0") is False

    profile = _mss_v4_profile(requires_engine=">= 3.4.0")
    compiled = compile_profile(
        profile,
        ["Appliance.Control.ToggleX", "Appliance.Control.Electricity"])
    assert not any("requires_engine" in error for error in compiled.errors)


def _composition_module(name, compositions, *, bound=True):
    from profile_engine.entity_modules import (
        CapabilityGroup, EntityModuleDefinition, EntityTemplate, FieldBinding)
    first = compositions[0]
    key = first.group if isinstance(first, CapabilityGroup) else first.name
    template = EntityTemplate(
        key="switch", platform="switch",
        state=(FieldBinding(key, "value", "value"),) if bound else ())
    return EntityModuleDefinition(
        name=name, version="1", min_engine=">=3.0",
        entities=(template,), composes=tuple(compositions),
        options_schema={"type": "object", "additionalProperties": True})


def _compile_single_capability(capability, *, grouped=False, abilities=(),
                               exceptions=None, optional=True, options=None,
                               firmware=None, bound=True):
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup)
    candidate = CapabilityCandidate(capability.name, "^1", 10)
    composition = (CapabilityGroup("group", (candidate,))
                   if grouped else candidate)
    module = _composition_module(
        "test.module", (composition,), bound=bound)
    entry = {
        "name": module.name, "version": module.version,
        "options": options or {},
    }
    if optional:
        entry["optional"] = True
    return _compile_custom(
        [module], [capability], abilities=abilities,
        module_entries=[entry], exceptions=exceptions, firmware=firmware)


def _observe(capability_name, *, namespace="test.ns", firmware=None):
    entry = {"namespace": namespace, "activate": capability_name}
    if firmware is not None:
        entry["firmware"] = firmware
    return entry


def _ability_action(action, ability, *, activate=None, firmware=None):
    entry = {"ability": ability}
    if activate is not None:
        entry["activate"] = activate
    if firmware is not None:
        entry["firmware"] = firmware
    return entry


@pytest.mark.parametrize("grouped", [False, True])
def test_invalid_ignore_constraints_do_not_feed_admission_vetoes(grouped):
    capability = _optional_capability(
        "test.cap", "Appliance.A", consumes_namespaces=("test.ns",))
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=["Appliance.A"],
        exceptions={
            "abilities": {"ignore": [
                _ability_action("ignore", "Appliance.A", firmware="garbage")]},
            "namespaces": {"ignore": [{
                "namespace": "test.ns", "firmware": "garbage"}]},
        },
        firmware="7.7.0")

    assert "switch" in compiled.entities
    assert compiled.errors == [
        "exceptions.abilities.ignore[0].firmware: invalid firmware constraint",
        "exceptions.namespaces.ignore[0].firmware: invalid firmware constraint",
    ]


@pytest.mark.parametrize("grouped", [False, True])
def test_invalid_observe_does_not_activate_capability_or_namespace(grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=[],
        exceptions={"namespaces": {"observe": [
            _observe("test.cap", namespace="test.observed",
                     firmware="garbage")]}},
        firmware="7.7.0")

    assert compiled.entities == {}
    assert "test.observed" not in compiled.namespaces
    assert compiled.errors == [
        "exceptions.namespaces.observe[0].firmware: invalid firmware constraint"]


@pytest.mark.parametrize("grouped", [False, True])
def test_observe_alone_preserves_selection_with_simple_ability_absence(grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=[],
        exceptions={"namespaces": {"observe": [_observe("test.cap")]}})

    assert compiled.errors == []
    assert "switch" in compiled.entities


@pytest.mark.parametrize("grouped", [False, True])
def test_observe_with_unmatched_firmware_does_not_activate(grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=[],
        exceptions={"namespaces": {"observe": [
            _observe("test.cap", namespace="test.observed",
                     firmware=">=7.6.20 <8.0")]}},
        firmware="8.1.0")

    assert compiled.errors == []
    assert compiled.entities == {}
    assert "test.observed" not in compiled.namespaces
    assert compiled.exceptions[0]["applied"] is False


@pytest.mark.parametrize("action", ["add", "ignore"])
@pytest.mark.parametrize("grouped", [False, True])
def test_ability_activate_records_are_not_observed_capabilities(
        action, grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=[],
        exceptions={"abilities": {action: [
            _ability_action(action, "Appliance.Other",
                            activate="test.cap")]}})

    assert compiled.errors == []
    assert compiled.entities == {}
    assert compiled.exceptions[0]["applied"] is True


@pytest.mark.parametrize("grouped", [False, True])
def test_optional_module_becomes_inactive_by_matched_ignore_veto(grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=["Appliance.A"],
        exceptions={
            "abilities": {"ignore": [_ability_action("ignore", "Appliance.A")]},
            "namespaces": {"observe": [_observe("test.cap")]},
        })

    assert compiled.entities == {}
    assert compiled.modules == ()
    assert compiled.errors == [
        "test.cap: explicitly ignored ability 'Appliance.A' is required"]
    assert compiled.effective_abilities == ()


@pytest.mark.parametrize("grouped", [False, True])
def test_unmatched_ignore_does_not_veto_and_observe_is_preserved(grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=[],
        exceptions={
            "abilities": {"ignore": [
                _ability_action("ignore", "Appliance.A",
                                firmware=">=7.6.20 <8.0")]},
            "namespaces": {"observe": [_observe("test.cap")]},
        },
        firmware="8.1.0")

    assert compiled.errors == []
    assert "switch" in compiled.entities


@pytest.mark.parametrize("grouped", [False, True])
def test_ignore_without_observe_keeps_downstream_selection_error(grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=["Appliance.A"],
        exceptions={"abilities": {"ignore": [
            _ability_action("ignore", "Appliance.A")]}},
        optional=False, bound=False)

    assert compiled.entities == {}
    assert ("test.cap: explicitly ignored ability 'Appliance.A' is required"
            in compiled.errors)
    assert any("no capability selected" in error
               for error in compiled.errors)


@pytest.mark.parametrize("grouped", [False, True])
def test_unknown_abilities_keep_optimistic_ignore_observe_behavior(grouped):
    capability = _optional_capability("test.cap", "Appliance.A")
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=None,
        exceptions={
            "abilities": {"ignore": [_ability_action("ignore", "Appliance.A")]},
            "namespaces": {"observe": [_observe("test.cap")]},
        })

    assert "switch" in compiled.entities
    assert compiled.abilities_unknown is True
    assert not any("explicitly ignored ability" in error
                   for error in compiled.errors)


@pytest.mark.parametrize("grouped", [False, True])
def test_unknown_abilities_still_enforce_namespace_veto(grouped):
    capability = _optional_capability(
        "test.cap", "Appliance.A", consumes_namespaces=("test.ns",))
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=None,
        exceptions={"namespaces": {
            "observe": [_observe("test.cap")],
            "ignore": [{"namespace": "test.ns"}],
        }})

    assert compiled.entities == {}
    assert "test.ns" not in compiled.namespaces
    assert compiled.errors == [
        "test.cap: ignored namespace 'test.ns' is required"]


def test_grouped_admission_precedes_option_validation():
    capability = _optional_capability(
        "test.cap", "Appliance.A",
        options_schema={
            "type": "object",
            "properties": {
                "payload_shape": {"type": "string", "enum": ["object"]},
            },
            "additionalProperties": False,
        })
    compiled = _compile_single_capability(
        capability, grouped=True, abilities=["Appliance.A"],
        exceptions={"abilities": {"ignore": [
            _ability_action("ignore", "Appliance.A")]}},
        options={"capabilities": {"group": {
            "options": {"payload_shape": "invalid"}}}})

    assert compiled.entities == {}
    assert ("test.cap: explicitly ignored ability 'Appliance.A' is required"
            in compiled.errors)
    assert not any("options" in error for error in compiled.errors)


@pytest.mark.parametrize(
    ("electricityx_total", "electricity_total"),
    [(40, 20), (20, 40)],
)
def test_grouped_ignore_error_is_emitted_on_either_side_of_winner(
        electricityx_total, electricity_total):
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup)
    candidate_priority = 5
    profile_priority = 10
    electricityx = _optional_capability(
        "electricityx", "Appliance.Ignored",
        priority=electricityx_total - candidate_priority - profile_priority)
    electricity = _optional_capability(
        "electricity", "Appliance.Keep",
        priority=electricity_total - candidate_priority - profile_priority)
    assert (candidate_priority + electricityx.priority + profile_priority
            == electricityx_total)
    assert (candidate_priority + electricity.priority + profile_priority
            == electricity_total)
    module = _composition_module(
        "test.priority",
        (CapabilityGroup("group", (
            CapabilityCandidate("electricityx", "^1", candidate_priority),
            CapabilityCandidate("electricity", "^1", candidate_priority),
        )),))
    compiled = _compile_custom(
        [module], [electricityx, electricity],
        abilities=["Appliance.Ignored", "Appliance.Keep"],
        module_entries=[{
            "name": module.name, "version": module.version,
            "options": {"capabilities": {"group": {
                "priority": profile_priority}}},
        }],
        exceptions={
            "abilities": {"ignore": [
                _ability_action("ignore", "Appliance.Ignored")]},
            "namespaces": {"observe": [_observe("electricityx")]},
        })

    assert compiled.entities["switch"].requires == ("Appliance.Keep",)
    assert ("electricityx: explicitly ignored ability "
            "'Appliance.Ignored' is required") in compiled.errors
    assert not any("priority tie" in error for error in compiled.errors)


@pytest.mark.parametrize("exclusion", ["enabled", "select"])
def test_grouped_candidate_excluded_before_admission_has_no_ignore_error(
        exclusion):
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup)
    electricityx = _optional_capability("electricityx", "Appliance.Ignored")
    electricity = _optional_capability("electricity", "Appliance.Keep")
    module = _composition_module(
        "test.excluded",
        (CapabilityGroup("group", (
            CapabilityCandidate("electricityx", "^1", 10),
            CapabilityCandidate("electricity", "^1", 10),
        )),))
    group_options = ({"enabled": False} if exclusion == "enabled"
                     else {"select": "electricity"})
    compiled = _compile_custom(
        [module], [electricityx, electricity], abilities=["Appliance.Keep"],
        module_entries=[{
            "name": module.name, "version": module.version,
            "optional": True,
            "options": {"capabilities": {"group": group_options}},
        }],
        exceptions={"abilities": {"ignore": [
            _ability_action("ignore", "Appliance.Ignored")]}})

    assert not any("explicitly ignored ability" in error
                   for error in compiled.errors)
    if exclusion == "enabled":
        assert compiled.entities == {}
    else:
        assert compiled.entities["switch"].requires == ("Appliance.Keep",)


@pytest.mark.parametrize("grouped", [False, True])
def test_optional_module_already_inactive_still_reports_evaluated_ignore(
        grouped):
    from profile_engine.entity_modules import (
        CapabilityCandidate, CapabilityGroup)
    missing = _optional_capability("test.missing", "Appliance.Missing")
    ignored = _optional_capability("test.ignored", "Appliance.Ignored")
    if grouped:
        compositions = (
            CapabilityGroup("missing", (
                CapabilityCandidate("test.missing", "^1", 10),)),
            CapabilityGroup("ignored", (
                CapabilityCandidate("test.ignored", "^1", 10),)),
        )
    else:
        compositions = (
            CapabilityCandidate("test.missing", "^1", 10),
            CapabilityCandidate("test.ignored", "^1", 10),
        )
    module = _composition_module("test.optional", compositions)
    compiled = _compile_custom(
        [module], [missing, ignored], abilities=[],
        module_entries=[{
            "name": module.name, "version": module.version,
            "optional": True, "options": {},
        }],
        exceptions={
            "abilities": {"ignore": [
                _ability_action("ignore", "Appliance.Ignored")]},
            "namespaces": {"observe": [_observe("test.ignored")]},
        })

    assert compiled.entities == {}
    assert compiled.modules == ()
    assert ("test.ignored: explicitly ignored ability "
            "'Appliance.Ignored' is required") in compiled.errors
    assert not any("test.missing: explicitly ignored ability" in error
                   for error in compiled.errors)


@pytest.mark.parametrize(
    "order",
    [("test.cap.a", "test.cap.b"), ("test.cap.b", "test.cap.a")],
)
def test_select_capability_early_return_when_a_becomes_refused(order):
    from profile_engine.entity_modules import (
        CapabilityCandidate)
    cap_a = _optional_capability("test.cap.a", "Appliance.Ignored")
    cap_b = _optional_capability("test.cap.b", "Appliance.Keep")
    module = _composition_module(
        "test.legacy",
        tuple(CapabilityCandidate(name, "^1", 10) for name in order),
        bound=False)
    entries = [{
        "name": module.name, "version": module.version, "options": {},
    }]
    baseline = _compile_custom(
        [module], [cap_a, cap_b],
        abilities=["Appliance.Ignored", "Appliance.Keep"],
        module_entries=entries)
    expected_baseline = ("Appliance.Ignored" if order[0] == "test.cap.a"
                         else "Appliance.Keep")
    assert baseline.errors == []
    assert baseline.entities["switch"].requires == (expected_baseline,)

    compiled = _compile_custom(
        [module], [cap_a, cap_b],
        abilities=["Appliance.Ignored", "Appliance.Keep"],
        module_entries=entries,
        exceptions={"abilities": {"ignore": [
            _ability_action("ignore", "Appliance.Ignored")]}})

    assert compiled.entities["switch"].requires == ("Appliance.Keep",)
    error = ("test.cap.a: explicitly ignored ability "
             "'Appliance.Ignored' is required")
    if order[0] == "test.cap.a":
        assert error in compiled.errors
    else:
        assert error not in compiled.errors


@pytest.mark.parametrize(
    "order",
    [("test.cap.a", "test.cap.b"), ("test.cap.b", "test.cap.a")],
)
def test_select_capability_early_return_when_a_becomes_observed(order):
    from profile_engine.entity_modules import (
        CapabilityCandidate)
    cap_a = _optional_capability("test.cap.a", "Appliance.A")
    cap_b = _optional_capability("test.cap.b", "Appliance.Ignored")
    module = _composition_module(
        "test.legacy",
        tuple(CapabilityCandidate(name, "^1", 10) for name in order),
        bound=False)
    entries = [{
        "name": module.name, "version": module.version, "options": {},
    }]
    ignore = {"abilities": {"ignore": [
        _ability_action("ignore", "Appliance.Ignored")]}}
    baseline = _compile_custom(
        [module], [cap_a, cap_b], abilities=["Appliance.Ignored"],
        module_entries=entries, exceptions=ignore)
    assert baseline.entities == {}

    compiled = _compile_custom(
        [module], [cap_a, cap_b], abilities=["Appliance.Ignored"],
        module_entries=entries,
        exceptions={
            "abilities": ignore["abilities"],
            "namespaces": {"observe": [_observe("test.cap.a")]},
        })

    assert compiled.entities["switch"].requires == ("Appliance.A",)
    error = ("test.cap.b: explicitly ignored ability "
             "'Appliance.Ignored' is required")
    if order[0] == "test.cap.a":
        assert error not in compiled.errors
    else:
        assert error in compiled.errors


@pytest.mark.parametrize("grouped", [False, True])
def test_ignored_observe_is_excluded_from_observed_caps(grouped):
    capability = _optional_capability(
        "test.cap", "Appliance.A", consumes_namespaces=("test.ns",))
    observe = _observe("test.cap", namespace="test.ignored")
    control = _compile_single_capability(
        capability, grouped=grouped, abilities=[],
        exceptions={"namespaces": {"observe": [observe]}})
    compiled = _compile_single_capability(
        capability, grouped=grouped, abilities=[],
        exceptions={"namespaces": {
            "observe": [observe],
            "ignore": [{"namespace": "test.ignored"}],
        }})

    # Without ignore, observe activates the capability despite the missing ability.
    assert control.errors == []
    assert "switch" in control.entities
    # The consumed namespace differs: no admission veto explains
    # the refusal. Only observed_caps provenance is filtered.
    assert compiled.entities == {}
    assert compiled.errors == []
    assert "test.ns" in compiled.namespaces
    assert "test.ignored" not in compiled.namespaces
    assert [item["applied"] for item in compiled.exceptions] == [True, True]


def test_direct_select_capability_enforces_ignored_namespace():
    capability = _optional_capability(
        "test.cap", "Appliance.A", consumes_namespaces=("test.ns",))
    baseline = _compile_single_capability(
        capability, grouped=False, abilities=["Appliance.A"],
        optional=False, bound=False)
    compiled = _compile_single_capability(
        capability, grouped=False, abilities=["Appliance.A"],
        exceptions={"namespaces": {"ignore": [{"namespace": "test.ns"}]}},
        optional=False, bound=False)

    # The ability subset would suffice without the direct namespace veto.
    assert baseline.errors == []
    assert "switch" in baseline.entities
    assert compiled.entities == {}
    assert "test.ns" not in compiled.namespaces
    assert compiled.errors == [
        "test.cap: ignored namespace 'test.ns' is required",
        "test.module: no capability selected for 'switch'",
    ]
