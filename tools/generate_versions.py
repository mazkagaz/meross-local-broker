#!/usr/bin/env python3
"""Generate the six README compatibility tables from docs/versions.yaml."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "versions.yaml"
BEGIN = "<!-- BEGIN VERSION TABLE -->"
END = "<!-- END VERSION TABLE -->"
HEADERS = {
    "en": ("Component", "Current version", "Notes"),
    "fr": ("Brique", "Version actuelle", "Remarques"),
}
GRADLE_VERSION_RE = re.compile(r'versionName\s+["\']([^"\']+)')
RECENT_LIMIT = 3


COMPONENT_KEYS = {"labels", "version", "notes"}
VERSION_KEYS = {"repository", "path", "format", "key"}
DOCUMENT_KEYS = {"repository", "path", "language", "rows"}


def load_registry(path: Path = REGISTRY) -> Dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("unsupported version registry schema")
    for key in ("components", "documents"):
        if not isinstance(data.get(key), dict) or not data[key]:
            raise ValueError(f"{key} must be a non-empty object")
    for name, component in data["components"].items():
        if not isinstance(component, dict):
            raise ValueError(f"component {name} must be an object")
        extra = set(component) - COMPONENT_KEYS
        if extra:
            raise ValueError(f"component {name} has unknown keys: {sorted(extra)}")
        version = component.get("version")
        if not isinstance(version, dict):
            raise ValueError(
                f"component {name} version must be a source object, "
                "not a literal version")
        extra = set(version) - VERSION_KEYS
        if extra:
            raise ValueError(
                f"component {name} version has unknown keys: {sorted(extra)}")
        if set(version) != VERSION_KEYS:
            raise ValueError(
                f"component {name} version must define "
                f"{sorted(VERSION_KEYS)}")
        if version["format"] not in ("yaml", "json", "gradle"):
            raise ValueError(f"component {name} has unsupported version format")
    for name, document in data["documents"].items():
        if not isinstance(document, dict):
            raise ValueError(f"document {name} must be an object")
        extra = set(document) - DOCUMENT_KEYS
        if extra:
            raise ValueError(f"document {name} has unknown keys: {sorted(extra)}")
        if set(document) != DOCUMENT_KEYS:
            raise ValueError(
                f"document {name} must define {sorted(DOCUMENT_KEYS)}")
    return data


def _source_value(root: Path, spec: Dict[str, Any]) -> str:
    path = root / str(spec["path"])
    text = path.read_text(encoding="utf-8")
    fmt = spec.get("format")
    if fmt == "json":
        value = json.loads(text).get(spec["key"])
    elif fmt == "yaml":
        value = yaml.safe_load(text).get(spec["key"])
    elif fmt == "gradle":
        match = GRADLE_VERSION_RE.search(text)
        value = match.group(1) if match else None
    else:
        raise ValueError(f"unsupported version source format: {fmt}")
    if value is None or str(value).strip() == "":
        raise ValueError(f"missing {spec.get('key')} in {path}")
    return str(value).strip()


def load_versions(registry: Dict[str, Any],
                  broker: Path, cloud: Path, pairer: Path) -> Dict[str, str]:
    roots = {"broker": broker, "cloud": cloud, "pairer": pairer}
    versions = {}
    for name, component in registry["components"].items():
        spec = component.get("version") or {}
        repository = spec.get("repository")
        if repository not in roots:
            raise ValueError(f"unknown version repository: {repository}")
        versions[name] = _source_value(roots[repository], spec)
    return versions


def _note(component: Dict[str, Any], language: str, name: str) -> str:
    notes = component.get("notes") or {}
    value = notes.get(language)
    if isinstance(value, str):
        return value
    if not isinstance(value, dict):
        raise ValueError(f"missing {language} note for {name}")
    minimum = value.get("minimum")
    recent = value.get("recent")
    changelog = value.get("changelog")
    if not isinstance(minimum, str) or not minimum:
        raise ValueError(f"missing {language} minimum note for {name}")
    if not isinstance(recent, list) or not all(
            isinstance(item, str) and item for item in recent):
        raise ValueError(f"invalid {language} recent notes for {name}")
    if not isinstance(changelog, str) or not changelog:
        raise ValueError(f"missing {language} changelog for {name}")
    parts = [minimum, *recent[:RECENT_LIMIT]]
    parts.append(f"[Changelog]({changelog})")
    return " ".join(parts)


def _table(registry: Dict[str, Any], versions: Dict[str, str],
           rows: List[str], language: str) -> str:
    header = HEADERS.get(language)
    if header is None:
        raise ValueError(f"unsupported language: {language}")
    cells = []
    for name in rows:
        component = registry["components"].get(name)
        if component is None:
            raise ValueError(f"unknown component: {name}")
        label = (component.get("labels") or {}).get(language)
        note = _note(component, language, name)
        if not label or not note:
            raise ValueError(f"missing {language} label or note for {name}")
        cells.append((label, versions[name], note))
    widths = [
        max(len(header[0]), *(len(row[0]) for row in cells)),
        max(len(header[1]), *(len(row[1]) for row in cells)),
        max(len(header[2]), *(len(row[2]) for row in cells)),
    ]
    lines = [
        "| " + " | ".join(cell.ljust(width)
                           for cell, width in zip(header, widths)) + " |",
        "| " + " | ".join("-" * width for width in widths) + " |",
    ]
    lines.extend(
        "| " + " | ".join(cell.ljust(width)
                           for cell, width in zip(row, widths)) + " |"
        for row in cells)
    return "\n".join(lines)


def render_document(text: str, registry: Dict[str, Any],
                    versions: Dict[str, str], document: Dict[str, Any]) -> str:
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError("a README must contain exactly one version-table marker pair")
    rows = document.get("rows")
    language = document.get("language")
    if not isinstance(rows, list) or language not in HEADERS:
        raise ValueError("invalid document definition")
    table = _table(registry, versions, rows, language)
    start = text.index(BEGIN) + len(BEGIN)
    end = text.index(END, start)
    return (text[:start].rstrip() + "\n\n" + table + "\n\n"
            + text[end:].lstrip("\n"))


def _roots(args) -> Tuple[Path, Path, Path]:
    return (Path(args.broker_root), Path(args.cloud_root),
            Path(args.pairer_root))


def _documents(registry: Dict[str, Any], only: str | None):
    for key, document in registry["documents"].items():
        if only and document.get("repository") != only:
            continue
        yield key, document


def _render_all(registry, roots, only):
    versions = load_versions(registry, *roots)
    rendered = []
    for key, document in _documents(registry, only):
        repository = document.get("repository")
        root = dict(zip(("broker", "cloud", "pairer"), roots)).get(repository)
        if root is None:
            raise ValueError(f"unknown document repository: {repository}")
        path = root / document["path"]
        text = path.read_text(encoding="utf-8")
        rendered.append((path, text,
                         render_document(text, registry, versions, document)))
    return rendered


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--broker-root", default=str(ROOT))
    parser.add_argument("--cloud-root", default=str(ROOT.parent / "meross-cloud"))
    parser.add_argument("--pairer-root",
                        default=str(ROOT.parent / "meross-local-pairer"))
    parser.add_argument("--only", choices=("broker", "cloud", "pairer"),
                        help="check only one repository's README files")
    parser.add_argument("--registry", default=str(REGISTRY))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    if args.check and args.write:
        parser.error("--check and --write are mutually exclusive")
    try:
        registry = load_registry(Path(args.registry))
        rendered = _render_all(registry, _roots(args), args.only)
    except (OSError, ValueError, KeyError, yaml.YAMLError) as error:
        print(f"version-table generation failed: {error}", file=sys.stderr)
        return 1
    stale = [(path, current) for path, current, new in rendered
             if current != new]
    if args.write:
        for path, _, new in rendered:
            path.write_text(new, encoding="utf-8")
        print("version tables updated" if stale else
              "version tables already in sync")
        return 0
    if stale:
        print("version tables are stale; run tools/generate_versions.py --write",
              file=sys.stderr)
        for path, _ in stale:
            print(f"  {path}", file=sys.stderr)
        return 1
    print("version tables are in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
