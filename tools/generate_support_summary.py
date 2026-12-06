#!/usr/bin/env python3
"""Generate the short supported-device summaries from the validation registry."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "validation" / "devices.yaml"
PROFILES = (ROOT / "meross_local_broker" / "rootfs" / "opt" /
            "custom_broker" / "device_profiles")
BEGIN = "<!-- BEGIN SUPPORT SUMMARY -->"
END = "<!-- END SUPPORT SUMMARY -->"
MATRIX = {
    "en": "https://github.com/mazkagaz/meross-local-broker/blob/main/docs/SUPPORT.md",
    "fr": "https://github.com/mazkagaz/meross-local-broker/blob/main/docs/SUPPORT.fr.md",
}
DOCUMENTS = (
    ("broker", "README.md", "en"),
    ("broker", "README.fr.md", "fr"),
    ("cloud", "README.md", "en"),
    ("cloud", "README.fr.md", "fr"),
    ("cloud", "info.md", "en"),
    ("cloud", "info.fr.md", "fr"),
    ("pairer", "README.md", "en"),
    ("pairer", "README.fr.md", "fr"),
)


def _load(path: Path) -> Dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("unsupported validation registry schema")
    if not isinstance(data.get("devices"), list):
        raise ValueError("devices must be a list")
    return data


def _names(devices: Iterable[Dict[str, Any]], status: str, lang: str) -> List[str]:
    names = []
    for device in devices:
        if device.get("status") != status:
            continue
        model = str(device.get("model") or "").strip()
        if not model:
            continue
        if device.get("reference"):
            model += " (reference)" if lang == "en" else " (référence)"
        names.append(model)
    return names


def _join(names: List[str], lang: str) -> str:
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    conjunction = " and " if lang == "en" else " et "
    return ", ".join(names[:-1]) + conjunction + names[-1]


def summary(devices: List[Dict[str, Any]], profile_count: int, lang: str) -> str:
    parts = []
    validated = _join(_names(devices, "validated", lang), lang)
    if validated:
        parts.append(validated + (" validated" if lang == "en" else " validés"))
    reported = _join(_names(devices, "reported", lang), lang)
    if reported:
        parts.append(reported + (" reported working" if lang == "en"
                                 else " signalés fonctionnels"))
    in_progress = _join(_names(devices, "in_progress", lang), lang)
    if in_progress:
        parts.append(in_progress + (" in progress" if lang == "en"
                                    else " en cours"))
    label = "**Device support at a glance:**" if lang == "en" else (
        "**Support des appareils en un coup d’œil :**")
    tail = (f"{profile_count} shipped profiles across the catalog. See the "
            "[supported-device matrix]" if lang == "en" else
            f"{profile_count} profils livrés dans le catalogue. Voir la "
            "[matrice des appareils supportés]")
    return f"{label} {' · '.join(parts)} · {tail}({MATRIX[lang]})."


def _profile_count() -> int:
    count = len(list(PROFILES.glob("*.yaml")))
    if count == 0:
        raise ValueError("no device profiles found")
    return count


def _render(text: str, body: str) -> str:
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError("expected exactly one support-summary marker pair")
    start = text.index(BEGIN) + len(BEGIN)
    end = text.index(END, start)
    return (text[:start].rstrip() + "\n\n" + body + "\n\n"
            + text[end:].lstrip("\n"))


def _roots(args) -> Dict[str, Path]:
    return {"broker": Path(args.broker_root), "cloud": Path(args.cloud_root),
            "pairer": Path(args.pairer_root)}


def _rendered(registry, roots, only=None) -> List[Tuple[Path, str, str]]:
    devices = registry.get("devices") or []
    count = _profile_count()
    result = []
    for repository, relative, lang in DOCUMENTS:
        if only and repository != only:
            continue
        path = roots[repository] / relative
        text = path.read_text(encoding="utf-8")
        result.append((path, text, _render(text, summary(devices, count, lang))))
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default=str(REGISTRY))
    parser.add_argument("--broker-root", default=str(ROOT))
    parser.add_argument("--cloud-root", default=str(ROOT.parent / "meross-cloud"))
    parser.add_argument("--pairer-root",
                        default=str(ROOT.parent / "meross-local-pairer"))
    parser.add_argument("--only", choices=("broker", "cloud", "pairer"))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    if args.check and args.write:
        parser.error("--check and --write are mutually exclusive")
    try:
        registry = _load(Path(args.registry))
        rendered = _rendered(registry, _roots(args), args.only)
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"support-summary generation failed: {error}", file=sys.stderr)
        return 1
    stale = [(path, current) for path, current, new in rendered
             if current != new]
    if args.write:
        for path, _, new in rendered:
            path.write_text(new, encoding="utf-8")
        print("support summaries updated" if stale else
              "support summaries already in sync")
        return 0
    if stale:
        print("support summaries are stale; run "
              "tools/generate_support_summary.py --write", file=sys.stderr)
        for path, _ in stale:
            print(f"  {path}", file=sys.stderr)
        return 1
    print("support summaries are in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
