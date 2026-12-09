"""Contract checks for the shared typed behavior-module registry."""
from __future__ import annotations

from profile_engine import ProfileMeta, compile_profile
from profile_engine.modules import ModuleDefinition, ModuleRegistry
from profile_engine.models import EntitySpec, FieldSpec, StateSpec

TOGGLE = "Appliance.Control.ToggleX"


def _profile():
    return {
        "schema_version": 2,
        "profile": {"id": "test.module", "version": "1"},
        "match": {"type": ["mss"]},
        "payloads": {
            TOGGLE: {
                "methods": ["GETACK", "PUSH"],
                "fields": {"onoff": {"type": "integer"}},
            },
        },
        "entities": [{
            "key": "switch",
            "platform": "switch",
            "state": {"namespace": TOGGLE, "fields": {"onoff": "onoff"}},
        }],
        "behavior": [{
            "name": "test.module",
            "version": "1",
            "requires": {"abilities": [TOGGLE]},
        }],
    }


def _module():
    def compile_fn(context, options):
        context.add_entity(EntitySpec(
            uid="ignored",
            key="module_switch",
            platform="switch",
            state=StateSpec(
                namespace=TOGGLE,
                fields={"onoff": FieldSpec(path="onoff")},
            ),
        ))

    return ModuleDefinition(
        name="test.module", version="1", min_engine=">=2.8.0",
        compile_fn=compile_fn)


def test_behavior_module_is_registered_and_compiled():
    compiled = compile_profile(
        ProfileMeta("test.module", "1", "test", None, None, _profile()),
        abilities=[TOGGLE],
        modules=ModuleRegistry([_module()]),
    )

    assert compiled.errors == []
    assert compiled.modules == ("test.module@1",)
    assert "module_switch" in compiled.entities


def test_behavior_requires_skips_module_without_ability():
    compiled = compile_profile(
        ProfileMeta("test.module", "1", "test", None, None, _profile()),
        abilities=[],
        modules=ModuleRegistry([_module()]),
    )

    assert compiled.errors == []
    assert compiled.modules == ()
    assert "module_switch" not in compiled.entities
