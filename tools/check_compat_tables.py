#!/usr/bin/env python3
"""Check the six README compatibility tables against repository versions."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
ISSUE = "compatibility table"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _versions(broker: Path, cloud: Path, pairer: Path) -> Dict[str, str]:
    broker_version = re.search(
        r'^version:\s*["\']?([^"\'\n]+)',
        _read(broker / "meross_local_broker" / "config.yaml"),
        re.MULTILINE)
    cloud_data = json.loads(_read(
        cloud / "custom_components" / "meross_local_cloud" / "manifest.json"))
    pairer_version = re.search(
        r'versionName\s+["\']([^"\']+)',
        _read(pairer / "app" / "build.gradle"))
    ha_version = json.loads(_read(cloud / "hacs.json")).get("homeassistant")
    if not broker_version or not pairer_version or not ha_version:
        raise ValueError("unable to read one of the repository versions")
    return {
        "broker": broker_version.group(1).strip(),
        "cloud": str(cloud_data["version"]),
        "pairer": pairer_version.group(1).strip(),
        "home_assistant": str(ha_version),
    }


def _table_rows(text: str) -> List[List[str]]:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if ("Current version" in line or "Version actuelle" in line) and \
                line.strip().startswith("|"):
            rows = []
            for row in lines[index + 1:]:
                if not row.strip().startswith("|"):
                    break
                cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
                if cells and all(set(cell) <= set("-: ") for cell in cells):
                    continue
                rows.append(cells)
            return rows
    raise ValueError(f"compatibility table not found ({ISSUE})")


def _table_versions(path: Path) -> Dict[str, str]:
    table = _table_rows(_read(path))
    result = {}
    for row in table:
        if len(row) >= 2:
            result[row[0].replace("**", "").strip()] = row[1].strip()
    return result


def _check_document(path: Path, expected: Dict[str, str]) -> List[str]:
    actual = _table_versions(path)
    errors = []
    for label, version in expected.items():
        if label not in actual:
            errors.append(f"{path}: missing row {label!r}")
        elif actual[label] != version:
            errors.append(
                f"{path}: {label}: {actual[label]!r} != {version!r}")
    return errors


def documents(broker: Path, cloud: Path, pairer: Path) -> List[Tuple[Path, Dict[str, str]]]:
    v = _versions(broker, cloud, pairer)
    return [
        (broker / "README.md", {
            "Meross Local Broker": v["broker"],
            "Meross Local Cloud": v["cloud"],
            "Meross Local Pairer": v["pairer"],
        }),
        (broker / "README.fr.md", {
            "Meross Local Broker": v["broker"],
            "Meross Local Cloud": v["cloud"],
            "Meross Local Pairer": v["pairer"],
        }),
        (cloud / "README.md", {
            "Meross Local Cloud": v["cloud"],
            "Meross Local Broker": v["broker"],
            "Meross Local Pairer": v["pairer"],
            "Home Assistant": v["home_assistant"],
        }),
        (cloud / "README.fr.md", {
            "Meross Local Cloud": v["cloud"],
            "Meross Local Broker": v["broker"],
            "Meross Local Pairer": v["pairer"],
            "Home Assistant": v["home_assistant"],
        }),
        (pairer / "README.md", {
            "Meross Local Pairer": v["pairer"],
            "Meross Local Broker": v["broker"],
            "Meross Local Cloud": v["cloud"],
        }),
        (pairer / "README.fr.md", {
            "Meross Local Pairer": v["pairer"],
            "Meross Local Broker": v["broker"],
            "Meross Local Cloud": v["cloud"],
        }),
    ]


def update_document(path: Path, expected: Dict[str, str]) -> bool:
    actual = _table_versions(path)
    missing = [label for label in expected if label not in actual]
    if missing:
        raise ValueError(f"{path}: missing rows {missing}")
    lines = _read(path).splitlines()
    changed = False
    in_table = False
    for index, line in enumerate(lines):
        if ("Current version" in line or "Version actuelle" in line) and \
                line.strip().startswith("|"):
            in_table = True
            continue
        if not in_table:
            continue
        if not line.strip().startswith("|"):
            break
        cells = line.split("|")
        if len(cells) < 3:
            continue
        label = cells[1].replace("**", "").strip()
        version = expected.get(label)
        if version is not None and cells[2].strip() != version:
            cells[2] = f" {version} "
            lines[index] = "|".join(cells)
            changed = True
    if changed:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker-root", default=str(ROOT))
    parser.add_argument("--cloud-root", default=str(ROOT.parent / "meross-cloud"))
    parser.add_argument("--pairer-root", default=str(ROOT.parent / "meross-local-pairer"))
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    broker, cloud, pairer = Path(args.broker_root), Path(args.cloud_root), Path(args.pairer_root)
    docs = documents(broker, cloud, pairer)
    if args.write:
        try:
            changed = [str(path) for path, expected in docs
                       if update_document(path, expected)]
        except ValueError as error:
            print(f"compatibility table update failed: {error}", file=sys.stderr)
            return 1
        print("\n".join(changed) if changed else "compatibility tables already in sync")
        return 0
    errors = []
    for path, expected in docs:
        errors.extend(_check_document(path, expected))
    if errors:
        print("compatibility table drift detected:", file=sys.stderr)
        print("\n".join(errors), file=sys.stderr)
        print("run tools/check_compat_tables.py --write", file=sys.stderr)
        return 1
    print("compatibility tables are in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
