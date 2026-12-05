#!/usr/bin/env python3
"""Generate the supported-device tables from a single validation registry.

The device profiles remain signed runtime assets; validation status is a
documentation concern and lives in docs/validation/devices.yaml.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "validation" / "devices.yaml"
DOCUMENTS = {
    "en": ROOT / "docs" / "SUPPORT.md",
    "fr": ROOT / "docs" / "SUPPORT.fr.md",
}
BEGIN = "<!-- BEGIN DEVICE TABLE -->"
END = "<!-- END DEVICE TABLE -->"
ISSUE_BASE = "https://github.com/mazkagaz/meross-local-cloud/issues"
STATUSES = {"validated", "reported", "in_progress", "untested"}


def _status_text(device: Dict[str, Any], lang: str) -> str:
    status = device["status"]
    if status == "validated":
        text = ("Supported — reference, validated" if lang == "en"
                else "Supporté — référence validée") if device.get("reference") else (
            "Supported — validated" if lang == "en" else "Supporté — validé")
        if device.get("firmware"):
            text += (f" on firmware {device['firmware']}" if lang == "en"
                     else f" en firmware {device['firmware']}")
    elif status == "reported":
        text = ("Supported — reported working by a community user"
                if lang == "en" else "Supporté — signalé fonctionnel par un utilisateur")
        if device.get("reported_at"):
            text += f" ({device['reported_at']})"
    elif status == "in_progress":
        text = ("Integration in progress" if lang == "en"
                else "En cours d'intégration")
    else:
        text = ("Supported by profile; hardware validation tracked in the issues"
                if lang == "en" else
                "Supportées par profil ; validation matérielle suivie dans les issues")
    if device.get("issue"):
        text += (f" ([#{device['issue']}]({ISSUE_BASE}/{device['issue']}))")
    return text


def _table(devices: List[Dict[str, Any]], lang: str) -> str:
    rows = []
    for device in devices:
        family = device.get(f"family_{lang}")
        if not family:
            raise ValueError(f"missing family_{lang} for {device.get('model')}")
        if device.get("status") not in STATUSES:
            raise ValueError(f"invalid status for {device.get('model')}: "
                             f"{device.get('status')}")
        rows.append((family, _status_text(device, lang)))
    header = ("Family", "Status") if lang == "en" else ("Famille", "Statut")
    widths = [max(len(header[0]), *(len(row[0]) for row in rows)),
              max(len(header[1]), *(len(row[1]) for row in rows))]
    lines = [
        "| " + " | ".join(cell.ljust(width)
                           for cell, width in zip(header, widths)) + " |",
        "| " + " | ".join("-" * width for width in widths) + " |",
    ]
    lines.extend(
        "| " + " | ".join(cell.ljust(width)
                           for cell, width in zip(row, widths)) + " |"
        for row in rows)
    return "\n".join(lines)


def render_document(text: str, registry: Dict[str, Any], lang: str) -> str:
    if BEGIN not in text or END not in text:
        raise ValueError(f"missing device-table markers in SUPPORT.{lang}")
    devices = registry.get("devices") or []
    table = _table(devices, lang)
    start = text.index(BEGIN) + len(BEGIN)
    end = text.index(END, start)
    text = (text[:start].rstrip() + "\n\n" + table + "\n\n"
            + text[end:].lstrip("\n"))
    date = registry.get("last_verified")
    if not date:
        raise ValueError("last_verified is required")
    if lang == "en":
        text = re.sub(r"\*\*Last verified:\*\* .*", f"**Last verified:** {date}", text, count=1)
    else:
        text = re.sub(r"\*\*Dernière vérification :\*\* .*",
                      f"**Dernière vérification :** {date}", text, count=1)
    return text


def load_registry(path: Path = REGISTRY) -> Dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("unsupported validation registry schema")
    if not isinstance(data.get("devices"), list):
        raise ValueError("devices must be a list")
    return data


def iter_changes() -> List[str]:
    registry = load_registry()
    changes = []
    for lang, path in DOCUMENTS.items():
        current = path.read_text(encoding="utf-8")
        rendered = render_document(current, registry, lang)
        if current != rendered:
            changes.append(str(path.relative_to(ROOT)))
    return changes


def write_documents() -> None:
    registry = load_registry()
    for lang, path in DOCUMENTS.items():
        current = path.read_text(encoding="utf-8")
        path.write_text(render_document(current, registry, lang), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.write:
        write_documents()
        print("SUPPORT documents updated")
        return 0
    changes = iter_changes()
    if changes:
        print("SUPPORT documents are stale; run tools/generate_support.py --write",
              file=sys.stderr)
        for change in changes:
            print(f"  {change}", file=sys.stderr)
        return 1
    print("SUPPORT documents are in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
