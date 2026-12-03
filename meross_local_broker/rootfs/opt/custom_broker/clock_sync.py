"""Per-device clock drift tracking and active sync policy.

The broker compares the timestamps carried by device messages with its own
receive time. A smoothed offset is used to avoid reacting to network jitter;
a sustained drift above the profile threshold triggers one Clock push.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

_LOGGER = logging.getLogger(__name__)

DEFAULT_WARN_AFTER_S = 2.0
DEFAULT_SYNC_AFTER_S = 5.0
DEFAULT_TOLERANCE_SAMPLES = 3
MIN_VALID_EPOCH = 1_000_000_000.0
SMOOTHING_ALPHA = 0.25
SYNC_COOLDOWN_S = 300.0


@dataclass(frozen=True)
class ClockPolicy:
    """Clock policy declared by a profile; defaults apply when omitted."""

    enabled: bool = True
    warn_after_s: float = DEFAULT_WARN_AFTER_S
    sync_after_s: float = DEFAULT_SYNC_AFTER_S
    tolerance_samples: int = DEFAULT_TOLERANCE_SAMPLES

    @classmethod
    def from_profile(cls, profile: Any) -> "ClockPolicy":
        """Build a policy from a profile document, ignoring invalid values."""
        raw = profile.get("clock") if isinstance(profile, dict) else None
        if not isinstance(raw, dict):
            return cls()

        enabled = raw.get("enabled", True)
        if not isinstance(enabled, bool):
            enabled = True

        warn_after = _number(raw.get("warn_after_s"), DEFAULT_WARN_AFTER_S)
        sync_after = _number(raw.get("sync_after_s"), DEFAULT_SYNC_AFTER_S)
        if sync_after < warn_after:
            sync_after = warn_after
        tolerance = raw.get("tolerance_samples", DEFAULT_TOLERANCE_SAMPLES)
        if not _is_int(tolerance) or tolerance < 1:
            tolerance = DEFAULT_TOLERANCE_SAMPLES
        return cls(
            enabled=enabled,
            warn_after_s=warn_after,
            sync_after_s=sync_after,
            tolerance_samples=int(tolerance),
        )


def _number(value: Any, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    value = float(value)
    return value if math.isfinite(value) and value >= 0 else default


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def parse_header_timestamp(header: Any) -> Optional[float]:
    """Return a valid epoch timestamp in seconds, or None.

    Boot-relative and zero timestamps are deliberately ignored: devices send
    them before their clock is synchronized, and treating them as drift would
    trigger an endless sync loop.
    """
    if not isinstance(header, dict):
        return None
    timestamp = header.get("timestamp")
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
        return None
    try:
        seconds = float(timestamp)
    except (OverflowError, TypeError, ValueError):
        return None
    if not math.isfinite(seconds) or seconds < MIN_VALID_EPOCH:
        return None

    millis = header.get("timestampMs", 0)
    if (isinstance(millis, bool) or not isinstance(millis, (int, float))
            or not 0 <= float(millis) < 1000):
        millis = 0
    return seconds + float(millis) / 1000.0


@dataclass
class _ClockState:
    offset: Optional[float] = None
    warned: bool = False
    over_samples: int = 0
    last_sync_at: Optional[float] = None


@dataclass
class ClockObserver:
    """Track offsets per device and invoke ``on_sync`` when drift persists."""

    alpha: float = SMOOTHING_ALPHA
    sync_cooldown_s: float = SYNC_COOLDOWN_S
    _states: Dict[str, _ClockState] = field(default_factory=dict)

    def observe(self, device_uuid: str, header: Any, received_at: float,
                policy: ClockPolicy, on_sync) -> bool:
        """Observe one device message; return True when its timestamp was valid."""
        if not policy.enabled:
            return False
        device_time = parse_header_timestamp(header)
        if device_time is None:
            return False

        raw_offset = device_time - float(received_at)
        state = self._states.setdefault(device_uuid, _ClockState())
        if state.offset is None:
            state.offset = raw_offset
        else:
            state.offset = (state.offset * (1.0 - self.alpha)
                            + raw_offset * self.alpha)
        drift = abs(state.offset)

        if drift > policy.warn_after_s and not state.warned:
            _LOGGER.warning(
                "Clock drift for device %s is %.1f s", device_uuid, drift)
            state.warned = True
        elif drift <= policy.warn_after_s:
            state.warned = False

        if drift > policy.sync_after_s:
            state.over_samples += 1
            if state.over_samples >= policy.tolerance_samples:
                can_sync = (
                    state.last_sync_at is None
                    or float(received_at) - state.last_sync_at
                    >= self.sync_cooldown_s
                )
                state.over_samples = 0
                if can_sync:
                    state.last_sync_at = float(received_at)
                    on_sync(device_uuid, int(received_at))
        else:
            state.over_samples = 0
        return True

    def offset(self, device_uuid: str) -> Optional[float]:
        state = self._states.get(device_uuid)
        return state.offset if state is not None else None

    def forget(self, device_uuid: str) -> None:
        self._states.pop(device_uuid, None)
