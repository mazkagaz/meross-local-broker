"""Helpers to build the ``Appliance.System.Time`` payload that Meross devices expect.

The Meross cloud pushes the timezone (plus the daylight-saving transition table, ``timeRule``)
to every device when it connects. Devices paired to this local broker never received it, and
at least the power-metering firmware keeps ``Appliance.Control.Electricity`` at zero until a
timezone is set. These functions are pure so they can be unit-tested without a broker.

``timeRule`` format (as sent by the official app): a list of ``[utc_timestamp, utc_offset_seconds, is_dst]``
entries, one per transition, in chronological order.
"""
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

try:  # Python >= 3.9
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover - Python 3.7/3.8 (add-on base image)
    from backports.zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_RULE_HORIZON_YEARS = 10
_COARSE_STEP = timedelta(days=1)
_LOOKBACK_DAYS = 370


def _rule_values(moment: datetime, tz) -> List[int]:
    """Return ``[utc_offset_seconds, is_dst]`` for ``moment`` in ``tz``."""
    local = moment.astimezone(tz)
    offset = local.utcoffset()
    dst = local.dst()
    return [
        int(offset.total_seconds()) if offset is not None else 0,
        1 if dst else 0,
    ]


def _rule_for(ts: int, tz) -> List[int]:
    return [int(ts), *_rule_values(
        datetime.fromtimestamp(ts, tz=timezone.utc), tz)]


def _bisect_transition(before_ts: int, after_ts: int, tz) -> int:
    """Given two epoch seconds with different rules, return the first second of the new rule."""
    reference = _rule_values(
        datetime.fromtimestamp(before_ts, tz=timezone.utc), tz)
    low, high = before_ts, after_ts
    while high - low > 1:
        middle = (low + high) // 2
        if _rule_values(
                datetime.fromtimestamp(middle, tz=timezone.utc), tz) == reference:
            low = middle
        else:
            high = middle
    return high


def _last_transition_at_or_before(start_ts: int, tz) -> int:
    """Return the last transition at or before ``start_ts``, or ``start_ts`` for a static zone."""
    reference = _rule_values(
        datetime.fromtimestamp(start_ts, tz=timezone.utc), tz)
    probe = int(start_ts)
    limit = probe - _LOOKBACK_DAYS * 86400
    while probe > limit:
        previous = probe - 86400
        if _rule_values(
                datetime.fromtimestamp(previous, tz=timezone.utc), tz) != reference:
            return _bisect_transition(previous, probe, tz)
        probe = previous
    return int(start_ts)


def build_time_rules(tz_name: str, start_ts: int, years: int = DEFAULT_RULE_HORIZON_YEARS) -> List[List[int]]:
    """Return the DST rules of ``tz_name`` starting with the rule active at ``start_ts``.

    The Meross cloud sends the last transition at or before the current time
    followed by the upcoming transitions. A list containing only future
    transitions leaves the device without an active offset, which power-metering
    firmwares treat as an invalid clock configuration.
    """
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError) as ex:
        raise ValueError("Unknown timezone '%s'" % tz_name) from ex

    rules = [_rule_for(_last_transition_at_or_before(start_ts, tz), tz)]
    start = datetime.fromtimestamp(start_ts, tz=timezone.utc)
    end = start + timedelta(days=365 * years)
    previous = start
    previous_rule = _rule_values(previous, tz)
    current = start
    while current < end:
        current = current + _COARSE_STEP
        current_rule = _rule_values(current, tz)
        if current_rule != previous_rule:
            transition_ts = _bisect_transition(
                int(previous.timestamp()), int(current.timestamp()), tz)
            rule = _rule_for(transition_ts, tz)
            if rule[0] > rules[-1][0]:
                rules.append(rule)
            previous_rule = current_rule
        previous = current
    return rules


def build_time_payload(tz_name: str, now_ts: int, years: int = DEFAULT_RULE_HORIZON_YEARS) -> Dict:
    """Build the payload of an ``Appliance.System.Time`` SET message."""
    return {
        "time": {
            "timestamp": int(now_ts),
            "timezone": tz_name,
            "timeRule": build_time_rules(tz_name, start_ts=now_ts, years=years),
        }
    }


def needs_time_sync(device_time: Optional[Dict], tz_name: Optional[str],
                    now_ts: Optional[int] = None) -> bool:
    """Tell whether the ``system.time`` section reported by a device needs a refresh.

    Matching the timezone name is not enough: newer firmwares also require a
    ``timeRule`` whose last past entry is active now. Without that entry the
    device considers its local time invalid and can keep power metering at zero.
    """
    if not tz_name:
        return False
    if device_time is None:
        return True
    if device_time.get("timezone") != tz_name:
        return True

    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        return False

    now = int(time.time()) if now_ts is None else int(now_ts)
    raw_rules = device_time.get("timeRule")
    if not isinstance(raw_rules, list) or not raw_rules:
        return True

    rules: List[List[int]] = []
    for raw_rule in raw_rules:
        if (not isinstance(raw_rule, (list, tuple)) or len(raw_rule) != 3
                or any(isinstance(value, bool) or not isinstance(value, int)
                       for value in raw_rule)):
            return True
        rules.append([int(value) for value in raw_rule])

    if any(rules[index][0] >= rules[index + 1][0]
           for index in range(len(rules) - 1)):
        return True

    active = None
    for rule in rules:
        if rule[0] <= now:
            active = rule
        else:
            break
    if active is None:
        return True

    expected_active = _rule_values(
        datetime.fromtimestamp(now, tz=timezone.utc), tz)
    if active[1:] != expected_active:
        return True

    expected_rules = build_time_rules(tz_name, now, years=1)
    if len(expected_rules) > 1:
        future = [rule for rule in rules if rule[0] > now]
        if not future:
            return True
        expected_next = expected_rules[1]
        if (future[0][0] != expected_next[0]
                or future[0][1:] != expected_next[1:]):
            return True
    return False
