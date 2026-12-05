#!/usr/bin/env python3
"""Build the English GitHub Release body from the add-on changelog."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
HEADING_RE = re.compile(r"^##\s+(\d+\.\d+\.\d+)\s+[—-]\s+(.+?)\s*$")
TAG_RE = re.compile(r"^v(\d+\.\d+\.\d+)$")
VERSION_RE = re.compile(
    r'^version:\s*["\']?([^"\'\n]+)', re.MULTILINE)


def _sections(text: str) -> List[Dict[str, object]]:
    sections: List[Dict[str, object]] = []
    current = None
    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if match:
            current = {
                "version": match.group(1),
                "title": match.group(2).strip(),
                "lines": [],
            }
            sections.append(current)
        elif current is not None:
            current["lines"].append(line)
    return sections


def release_notes(text: str, version: str) -> Tuple[str, str]:
    for section in _sections(text):
        if section["version"] != version:
            continue
        body = "\n".join(section["lines"]).strip()
        if not body:
            raise ValueError(f"changelog section {version} is empty")
        return str(section["title"]), body
    raise ValueError(f"changelog has no section for {version}")


def tag_version(tag: str) -> str:
    match = TAG_RE.fullmatch(tag)
    if match is None:
        raise ValueError(
            f"tag {tag!r} is not a stable vX.Y.Z release tag")
    return match.group(1)


def configured_version(config: Path) -> str:
    match = VERSION_RE.search(config.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError(f"cannot read version from {config}")
    return match.group(1).strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True,
                        help="release tag, for example v1.10.2")
    parser.add_argument("--changelog", default=str(
        ROOT / "meross_local_broker" / "CHANGELOG.md"))
    parser.add_argument("--config", default=str(
        ROOT / "meross_local_broker" / "config.yaml"))
    parser.add_argument("--output",
                        help="write the release body to this file")
    parser.add_argument("--title", action="store_true",
                        help="print the release title instead of the body")
    args = parser.parse_args(argv)
    try:
        version = tag_version(args.tag)
        actual = configured_version(Path(args.config))
        if actual != version:
            raise ValueError(
                f"tag {args.tag} does not match config version {actual}")
        title, body = release_notes(
            Path(args.changelog).read_text(encoding="utf-8"), version)
    except (OSError, ValueError) as error:
        print(f"release notes error: {error}", file=sys.stderr)
        return 1
    if args.title:
        print(f"{version} — {title}")
    elif args.output:
        Path(args.output).write_text(
            f"## {version} — {title}\n\n{body}\n", encoding="utf-8")
    else:
        print(f"## {version} — {title}\n\n{body}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
