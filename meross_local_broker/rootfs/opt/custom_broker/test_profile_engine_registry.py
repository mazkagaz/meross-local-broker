"""Directional integration-update detection in the shared registry."""
from profile_engine.constants import ENGINE_VERSION
from profile_engine.registry import (
    ProfileRegistry,
    engine_manifest_is_newer,
    engine_requirement_needs_newer,
)


def _entry(profile_id, requires):
    data = {
        "schema_version": 2,
        "profile": {
            "id": profile_id,
            "version": "1",
            "requires_engine": requires,
        },
        "match": {"type": ["test"]},
        "payloads": {},
        "entities": [],
    }
    return {
        "id": profile_id,
        "version": "1",
        "requires_engine": requires,
        "source": "test",
        "hash": "h",
        "profile": data,
    }


def _registry(requires):
    return ProfileRegistry.from_catalog({
        "schema_version": 2,
        "revision": "test",
        "engine": {"version": ENGINE_VERSION, "modules": []},
        "profiles": [_entry("test.profile", requires)],
    })


def test_legacy_engine_profile_does_not_require_an_update():
    registry = _registry("<2.8")

    assert registry.profiles == {}
    assert registry.skipped[0].requires_newer_engine is False
    assert registry.requires_integration_update is False


def test_newer_engine_profile_requires_an_update():
    registry = _registry(">=99.0")

    assert registry.profiles == {}
    assert registry.skipped[0].requires_newer_engine is True
    assert registry.requires_integration_update is True


def test_engine_requirement_direction():
    assert engine_requirement_needs_newer(">=3.6") is True
    assert engine_requirement_needs_newer(">3.5") is True
    assert engine_requirement_needs_newer("==3.6") is True
    assert engine_requirement_needs_newer(">=3.5") is False
    assert engine_requirement_needs_newer(">3.4") is False
    assert engine_requirement_needs_newer("==3.5") is False
    assert engine_requirement_needs_newer(">=3.4") is False
    assert engine_requirement_needs_newer(">3.3") is False
    assert engine_requirement_needs_newer("==3.4") is False
    assert engine_requirement_needs_newer("<3.5") is False
    assert engine_requirement_needs_newer("<=3.4") is False
    assert engine_requirement_needs_newer("<3.2") is False
    assert engine_requirement_needs_newer("<=3.2") is False
    assert engine_requirement_needs_newer("==3.2") is False


def test_engine_manifest_direction():
    assert engine_manifest_is_newer("3.6.0") is True
    assert engine_manifest_is_newer("3.5.0") is False
    assert engine_manifest_is_newer("3.4.0") is False
    assert engine_manifest_is_newer("3.3.0") is False
    assert engine_manifest_is_newer("3.0.0") is False


def test_schema4_profile_is_skipped_by_an_older_engine():
    data = {
        "schema_version": 4,
        "profile": {
            "id": "test.schema4",
            "version": "1",
            "requires_engine": ">=4.0",
        },
        "match": {"kind": "device", "type": ["test"]},
        "entities": [],
        "modules": [],
    }
    registry = ProfileRegistry.from_catalog({
        "schema_version": 2,
        "revision": "test",
        "engine": {"version": ENGINE_VERSION, "modules": []},
        "profiles": [{
            "id": "test.schema4",
            "version": "1",
            "requires_engine": ">=4.0",
            "source": "test",
            "hash": "h",
            "profile": data,
        }],
    })

    assert registry.profiles == {}
    assert registry.skipped[0].requires_newer_engine is True
    assert registry.requires_integration_update is True
