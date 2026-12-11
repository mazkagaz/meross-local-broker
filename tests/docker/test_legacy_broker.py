"""Check the integration fallback against the real broker 2.2 catalog."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main(catalog_path: str, cloud_root: str) -> int:
    sys.path.insert(0, str(Path(cloud_root) / "custom_components"))
    from meross_local_cloud.profiles import (
        MatchContext,
        ProfileRegistry,
        match_profile,
    )

    text = Path(catalog_path).read_text(encoding="utf-8")
    line = next(
        item for item in reversed(text.splitlines())
        if item.strip().startswith("{"))
    payload = json.loads(line)
    assert payload["engine"]["version"] == "3.2.0"
    registry = ProfileRegistry.from_catalog(payload)
    ids = set(registry.profiles)
    assert "meross.mss310.v4" in ids
    assert "meross.msl610.v4" in ids
    assert not any(profile_id.endswith(".v4s") for profile_id in ids)

    cases = (
        ("mss310", {"Appliance.Control.ToggleX"},
         "meross.mss310.v4"),
        ("msl610", {"Appliance.Control.Light",
                    "Appliance.Control.ToggleX"},
         "meross.msl610.v4"),
        ("mrs100", {"Appliance.RollerShutter.State"},
         "meross.mrs100"),
    )
    for device_type, abilities, expected in cases:
        result = match_profile(
            registry,
            MatchContext(
                type=device_type,
                abilities=frozenset(abilities),
            ),
        )
        assert result.profile is not None, device_type
        assert result.profile.id == expected, (
            device_type, result.profile.id)
    print("broker 2.2 fallback: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
