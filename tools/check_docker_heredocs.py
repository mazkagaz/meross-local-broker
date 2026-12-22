#!/usr/bin/env python3
"""Detect docker run/exec heredocs missing the -i flag in tests/docker/*.sh.

A heredoc piped to ``docker run`` or ``docker exec`` without ``-i`` lets the
command read EOF immediately: the embedded script then exits successfully
without evaluating anything, which silently disables the check. This guard
scans the Docker test scripts and reports every offending command as
file:line, exiting 1 when any is found.

Host-side heredocs (``cat > file``, ``python3 -``) are ignored, and so are
herestrings (``<<<``), which are not heredocs. Multi-line commands joined
with backslash continuations are reconstituted before analysis, and heredoc
bodies are skipped. Standard library only.

Known limit: the ``-i`` flag is searched among the tokens of the docker
command up to the heredoc operator; an ``-i`` meant for the inner command
rather than for docker itself would be accepted.
"""
from __future__ import annotations

import argparse
import re
import shlex
import sys
from pathlib import Path
from typing import Iterable, Iterator, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
DOCKER_TESTS = ROOT / "tests" / "docker"

HEREDOC_RE = re.compile(
    r"(?<!<)<<(?!<)(-?)\s*(?:'([^']+)'|\"([^\"]+)\"|([A-Za-z_][A-Za-z0-9_]*))")
SHORT_FLAGS_RE = re.compile(r"-[A-Za-z]+")


def _heredoc_marker(command: str) -> Optional[Tuple[str, bool]]:
    """Return (tag, strip_tabs) for the first heredoc operator, if any.

    Herestrings (``<<<``) are not heredocs: the lookarounds in
    HEREDOC_RE reject them, so they neither count as markers nor
    disturb the scan of the following lines.
    """
    match = HEREDOC_RE.search(command)
    if match is None:
        return None
    tag = match.group(2) or match.group(3) or match.group(4)
    return tag, match.group(1) == "-"


def _is_continuation(line: str) -> bool:
    return line.rstrip("\n").endswith("\\")


def _is_tag_line(line: str, tag: str, strip_tabs: bool) -> bool:
    candidate = line.rstrip("\n")
    if strip_tabs:
        candidate = candidate.lstrip("\t")
    return candidate == tag


def _logical_commands(lines: List[str]) -> Iterator[Tuple[int, str]]:
    """Yield (lineno, command) pairs, reconstituting continuations and
    skipping heredoc bodies."""
    index = 0
    total = len(lines)
    while index < total:
        start = index + 1
        parts = [lines[index]]
        while _is_continuation(parts[-1]) and index + 1 < total:
            index += 1
            parts.append(lines[index])
        command = "\n".join(parts)
        yield start, command
        index += 1
        marker = _heredoc_marker(command)
        if marker is None:
            continue
        tag, strip_tabs = marker
        while index < total:
            line = lines[index]
            index += 1
            if _is_tag_line(line, tag, strip_tabs):
                break


def _tokens(command: str) -> List[str]:
    # Backslash-newline continuations are removed first: outside quotes they
    # join lines in bash, and shlex does not reliably swallow them.
    logical = command.replace("\\\n", " ")
    try:
        return shlex.split(logical, posix=True)
    except ValueError:
        return logical.split()


def _has_interactive_flag(tokens: Iterable[str]) -> bool:
    for token in tokens:
        if token in ("-i", "--interactive"):
            return True
        if SHORT_FLAGS_RE.fullmatch(token) and "i" in token[1:]:
            return True
    return False


def find_violations(path: Path) -> List[Tuple[int, str]]:
    """Return (lineno, command) for each docker heredoc missing -i."""
    violations: List[Tuple[int, str]] = []
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    for lineno, command in _logical_commands(lines):
        match = HEREDOC_RE.search(command)
        if match is None:
            continue
        head = command[:match.start()]
        tokens = _tokens(head)
        for position, token in enumerate(tokens[:-1]):
            if token != "docker" or tokens[position + 1] not in ("run", "exec"):
                continue
            if not _has_interactive_flag(tokens[position + 2:]):
                violations.append((lineno, command))
            break
    return violations


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "scripts", nargs="*", type=Path,
        help="scripts to scan (default: tests/docker/*.sh)")
    args = parser.parse_args(argv)
    scripts = args.scripts or sorted(DOCKER_TESTS.glob("*.sh"))
    violations = []
    for script in scripts:
        for lineno, command in find_violations(script):
            violations.append((script, lineno, command))
    for script, lineno, command in violations:
        first_line = command.splitlines()[0].strip()
        print(f"ERROR: {_display(script)}:{lineno}: "
              f"docker heredoc without -i: {first_line}", file=sys.stderr)
    if violations:
        return 1
    print("docker heredocs: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
