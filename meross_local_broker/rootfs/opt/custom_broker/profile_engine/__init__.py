"""Shared, Home-Assistant-free profile engine (vendored).

Source of truth: mazkagaz/meross-local-cloud, custom_components/meross_cloud/
profiles/. Do not edit these modules here: run tools/sync_profile_engine.py
from the broker repository and keep the pinned commit in UPSTREAM.md.
"""
from .compiler import (
    ProfileCompiler,
    compile_profile,
    expand_channel_entities,
)
from .constants import ENGINE_VERSION
from .match import MatchContext, MatchResult, match_candidates, match_profile
from .builtin import (
    DEFAULT_CAPABILITIES,
    DEFAULT_ENTITY_MODULES,
    DEFAULT_REGISTRY,
)
from .capabilities import (
    CapabilityContractError,
    CapabilityDefinition,
    CapabilityRegistry,
    EMPTY_CAPABILITIES,
)
from .entity_modules import (
    CapabilityCandidate,
    CapabilityGroup,
    EMPTY_ENTITY_MODULES,
    EntityModuleContractError,
    EntityModuleDefinition,
    EntityModuleRegistry,
    EntityTemplate,
)
from .manifest import build_engine_manifest
from .modules import (
    CalendarEventView,
    CommandRequest,
    CompileContext,
    EMPTY_REGISTRY,
    ModuleContractError,
    ModuleDefinition,
    ModuleRegistry,
    RuntimeContext,
    SubDeviceDiscovery,
)
from .models import (
    CommandSpec,
    CompiledProfile,
    EntitySpec,
    FieldSpec,
    NamespaceSpec,
    PollingSpec,
    ProfileMeta,
    StateSpec,
    SubDeviceTemplate,
)
from .paths import MISSING, get_path, parse_path, substitute
from .registry import ProfileRegistry
from .runtime import DeviceRuntime, EntityState, SubDeviceRuntime

__all__ = [
    "ENGINE_VERSION",
    "CapabilityContractError",
    "CapabilityDefinition",
    "CapabilityRegistry",
    "DEFAULT_CAPABILITIES",
    "DEFAULT_ENTITY_MODULES",
    "EMPTY_CAPABILITIES",
    "EMPTY_ENTITY_MODULES",
    "EntityModuleContractError",
    "EntityModuleDefinition",
    "EntityModuleRegistry",
    "EntityTemplate",
    "CapabilityCandidate",
    "CapabilityGroup",
    "build_engine_manifest",
    "CalendarEventView",
    "CommandRequest",
    "CommandSpec",
    "DEFAULT_REGISTRY",
    "EMPTY_REGISTRY",
    "CompileContext",
    "CompiledProfile",
    "DeviceRuntime",
    "EntitySpec",
    "EntityState",
    "FieldSpec",
    "MISSING",
    "MatchContext",
    "MatchResult",
    "ModuleContractError",
    "ModuleDefinition",
    "ModuleRegistry",
    "NamespaceSpec",
    "PollingSpec",
    "ProfileCompiler",
    "ProfileMeta",
    "ProfileRegistry",
    "RuntimeContext",
    "StateSpec",
    "SubDeviceDiscovery",
    "SubDeviceRuntime",
    "SubDeviceTemplate",
    "compile_profile",
    "expand_channel_entities",
    "get_path",
    "match_candidates",
    "match_profile",
    "parse_path",
    "substitute",
]
