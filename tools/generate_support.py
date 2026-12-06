#!/usr/bin/env python3
"""Generate the supported-device tables from a single validation registry."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "validation" / "devices.yaml"
PROFILES = (ROOT / "meross_local_broker" / "rootfs" / "opt" /
            "custom_broker" / "device_profiles")
DOCUMENTS = {
    "en": ROOT / "docs" / "SUPPORT.md",
    "fr": ROOT / "docs" / "SUPPORT.fr.md",
}
BEGIN = "<!-- BEGIN DEVICE TABLE -->"
END = "<!-- END DEVICE TABLE -->"
BEGIN_PROFILES = "<!-- BEGIN PROFILE TABLE -->"
END_PROFILES = "<!-- END PROFILE TABLE -->"
ISSUE_BASE = "https://github.com/mazkagaz/meross-local-cloud/issues"
STATUSES = {"validated", "reported", "in_progress", "untested"}


def _hardware_text(device: Dict[str, Any], lang: str) -> str:
    status = device["status"]
    if status == "validated":
        if device.get("reference"):
            text = "Reference — validated" if lang == "en" else "Référence — validé"
        else:
            text = "Validated" if lang == "en" else "Validé"
        if device.get("firmware"):
            text += (f" (firmware {device['firmware']})" if lang == "en"
                     else f" (firmware {device['firmware']})")
    elif status == "reported":
        text = "Reported working" if lang == "en" else "Rapporté fonctionnel"
        if device.get("reported_at"):
            text += f" ({device['reported_at']})"
    elif status == "in_progress":
        text = "In progress" if lang == "en" else "En cours"
    else:
        text = "Not validated" if lang == "en" else "Non validé"
    return text


def _notes_text(device: Dict[str, Any]) -> str:
    if device.get("issue"):
        return f"[#{device['issue']}]({ISSUE_BASE}/{device['issue']})"
    return "—"


def _table(devices: List[Dict[str, Any]], lang: str) -> str:
    rows = []
    for device in devices:
        family = device.get(f"family_{lang}")
        category = device.get(f"category_{lang}")
        if not family:
            raise ValueError(f"missing family_{lang} for {device.get('model')}")
        if not category:
            raise ValueError(f"missing category_{lang} for {device.get('model')}")
        if device.get("status") not in STATUSES:
            raise ValueError(f"invalid status for {device.get('model')}: "
                             f"{device.get('status')}")
        profile = "Yes" if device.get("profile") else "No"
        if lang == "fr":
            profile = "Oui" if device.get("profile") else "Non"
        rows.append((family, category, profile,
                     _hardware_text(device, lang), _notes_text(device)))
    header = (("Family", "Category", "Profile + tests", "Real hardware", "Notes")
              if lang == "en" else
              ("Famille", "Catégorie", "Profil + tests", "Matériel réel", "Remarques"))
    widths = [max(len(header[index]), *(len(row[index]) for row in rows))
              for index in range(len(header))]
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


def _load_profiles() -> List[Tuple[str, str]]:
    profiles = []
    for path in sorted(PROFILES.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        profile = (data or {}).get("profile") or {}
        match = (data or {}).get("match") or {}
        profile_id = profile.get("id")
        models = match.get("type") or []
        if not isinstance(profile_id, str):
            raise ValueError(f"profile {path.name} has no id")
        if isinstance(models, str):
            models = [models]
        profiles.append((profile_id, ", ".join(str(model) for model in models)))
    if not profiles:
        raise ValueError("no device profiles found")
    return profiles


def _profile_table(profiles: List[Tuple[str, str]], lang: str) -> str:
    header = ("Profile", "Model types") if lang == "en" else (
        "Profil", "Types de modèles")
    widths = [max(len(header[0]), *(len(row[0]) for row in profiles)),
              max(len(header[1]), *(len(row[1]) for row in profiles))]
    lines = [
        "| " + " | ".join(cell.ljust(width)
                           for cell, width in zip(header, widths)) + " |",
        "| " + " | ".join("-" * width for width in widths) + " |",
    ]
    lines.extend(
        "| " + " | ".join(cell.ljust(width)
                           for cell, width in zip(row, widths)) + " |"
        for row in profiles)
    return "\n".join(lines)


def _replace(text: str, begin: str, end: str, body: str) -> str:
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError(f"expected one {begin!r} / {end!r} pair")
    start = text.index(begin) + len(begin)
    stop = text.index(end, start)
    return (text[:start].rstrip() + "\n\n" + body + "\n\n"
            + text[stop:].lstrip("\n"))


def render_document(text: str, registry: Dict[str, Any], lang: str,
                    profiles: List[Tuple[str, str]] | None = None) -> str:
    profiles = profiles if profiles is not None else []
    devices = registry.get("devices") or []
    text = _replace(text, BEGIN, END, _table(devices, lang))
    text = _replace(text, BEGIN_PROFILES, END_PROFILES,
                    _profile_table(profiles, lang))
    date = registry.get("last_verified")
    if not date:
        raise ValueError("last_verified is required")
    if lang == "en":
        text = re.sub(r"\*\*Last verified:\*\* .*", f"**Last verified:** {date}",
                      text, count=1)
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


def _render_all() -> List[Tuple[Path, str, str]]:
    registry = load_registry()
    profiles = _load_profiles()
    rendered = []
    for lang, path in DOCUMENTS.items():
        current = path.read_text(encoding="utf-8")
        rendered.append((path, current,
                         render_document(current, registry, lang, profiles)))
    return rendered


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.check and args.write:
        parser.error("--check and --write are mutually exclusive")
    try:
        rendered = _render_all()
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"SUPPORT generation failed: {error}", file=sys.stderr)
        return 1
    stale = [(path, current) for path, current, new in rendered
             if current != new]
    if args.write:
        for path, _, new in rendered:
            path.write_text(new, encoding="utf-8")
        print("SUPPORT documents updated" if stale else
              "SUPPORT documents already in sync")
        return 0
    if stale:
        print("SUPPORT documents are stale; run tools/generate_support.py --write",
              file=sys.stderr)
        for path, _ in stale:
            print(f"  {path}", file=sys.stderr)
        return 1
    print("SUPPORT documents are in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
