#!/usr/bin/env python3
"""Generate or verify the shared engine manifest.

The manifest is generated from the typed module registry. It is never edited
by hand; M0 only establishes the deterministic format.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List

ROOT = Path(__file__).resolve().parents[1]
CUSTOM = ROOT / "meross_local_broker" / "rootfs" / "opt" / "custom_broker"
DEFAULT_OUTPUT = CUSTOM / "engine_manifest.json"
sys.path.insert(0, str(CUSTOM))

from profile_engine import build_engine_manifest  # noqa: E402


def canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def contract_hash(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def build_manifest(
        capabilities: Iterable[Dict[str, Any]] = (),
        coverage_hash: str | None = None,
) -> Dict[str, Any]:
    del capabilities  # capabilities are owned by the shared registry
    return build_engine_manifest(coverage_hash=coverage_hash)


def render(manifest: Dict[str, Any]) -> str:
    return json.dumps(manifest, indent=2, sort_keys=True) + "\n"


def check(output: Path, manifest: Dict[str, Any]) -> List[str]:
    if not output.is_file():
        return [f"missing {output}"]
    try:
        actual = json.loads(output.read_text(encoding="utf-8"))
    except Exception as error:  # noqa: BLE001 - report the manifest
        return [f"{output}: {error}"]
    if actual != json.loads(render(manifest)):
        return [f"{output} is stale; run tools/generate_engine_manifest.py --write"]
    return []


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    output = Path(args.output)
    manifest = build_manifest()
    if args.write:
        output.write_text(render(manifest), encoding="utf-8")
        print(f"wrote {output}")
        return 0
    errors = check(output, manifest)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("engine manifest is up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
