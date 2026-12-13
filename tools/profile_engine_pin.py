#!/usr/bin/env python3
"""Classify and manage the pinned shared profile engine.

The shared engine is copied byte-for-byte from the integration and pinned in
the broker workflows.  This helper makes the pin operation deterministic:

* classify a lot from the real diff against the shared-engine file list;
* require a merged cloud commit, not a branch or a tag;
* synchronise from a temporary worktree pinned on that commit;
* update the four workflow refs and ``UPSTREAM.md`` atomically;
* verify the result byte-for-byte.

It never commits, tags or releases.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Iterable, Sequence

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

from sync_profile_engine import FILES  # noqa: E402

SHARED_PREFIX = (
    "meross_local_broker/rootfs/opt/custom_broker/profile_engine/")
PIN_FILES = (
    ROOT / ".github" / "workflows" / "ci.yaml",
    ROOT / ".github" / "workflows" / "release.yaml",
)
REF_RE = re.compile(r"(?m)^(\s*ref:\s*)([0-9a-f]{40})(\s*)$")


def classify_paths(paths: Iterable[str]) -> list[str]:
    """Return the shared-engine files present in a changed-path list."""
    shared = {f"{SHARED_PREFIX}{name}" for name in FILES}
    return sorted(path for path in paths if path in shared)


def read_refs() -> list[str]:
    refs: list[str] = []
    for path in PIN_FILES:
        if not path.is_file():
            raise SystemExit(f"missing pin file: {path}")
        refs.extend(match.group(2) for match in REF_RE.finditer(
            path.read_text(encoding="utf-8")))
    return refs


def _git(*args: str, cwd: Path = ROOT) -> str:
    result = subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout.strip()


def changed_paths(base: str, head: str = "HEAD") -> list[str]:
    output = _git("diff", "--name-only", f"{base}...{head}")
    return [line for line in output.splitlines() if line.strip()]


def validate_commit(cloud: Path, commit: str, main_ref: str) -> None:
    if not cloud.is_dir():
        raise SystemExit(f"cloud source not found: {cloud}")
    try:
        _git("cat-file", "-e", f"{commit}^{{commit}}", cwd=cloud)
    except subprocess.CalledProcessError:
        raise SystemExit(f"unknown cloud commit: {commit}") from None
    parents = _git("rev-list", "--parents", "-n", "1", commit,
                   cwd=cloud).split()
    if len(parents) != 3:
        raise SystemExit(f"{commit} is not a merge commit")
    if subprocess.run(
            ["git", "-C", str(cloud), "merge-base", "--is-ancestor",
             commit, main_ref], capture_output=True).returncode != 0:
        raise SystemExit(f"{commit} is not an ancestor of {main_ref}")


DEFAULT_CLOUD_REPO = "mazkagaz/meross-local-cloud"


def _resolve_cloud_pr_api(number: int, repo: str) -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit(
            "gh is unavailable and GITHUB_TOKEN/GH_TOKEN is not set")
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/pulls/{number}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        })
    try:
        with urllib.request.urlopen(request) as response:
            payload = json.load(response)
    except Exception as error:  # noqa: BLE001 - report the API failure
        raise SystemExit(
            f"cannot resolve cloud PR #{number}: {error}") from None
    commit = payload.get("merge_commit_sha")
    if not payload.get("merged") or not isinstance(commit, str):
        raise SystemExit(f"cloud PR #{number} is not merged")
    return commit


def resolve_cloud_pr(number: int, repo: str = DEFAULT_CLOUD_REPO) -> str:
    """Resolve the merge commit of a merged GitHub pull request."""
    command = [
        "gh", "pr", "view", str(number), "--repo", repo,
        "--json", "mergeCommit", "--jq", ".mergeCommit.oid",
    ]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True)
    except FileNotFoundError:
        commit = _resolve_cloud_pr_api(number, repo)
    else:
        if result.returncode != 0:
            commit = _resolve_cloud_pr_api(number, repo)
        else:
            commit = result.stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SystemExit(
            f"cloud PR #{number} has no merge commit: {commit!r}")
    return commit


def _worktree(cloud: Path, commit: str):
    temp = tempfile.TemporaryDirectory(prefix="profile-engine-pin-")
    path = Path(temp.name) / "cloud"
    subprocess.run(
        ["git", "-C", str(cloud), "worktree", "add", "--detach",
         str(path), commit], check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return temp, path


def _sync(source: Path) -> None:
    subprocess.run(
        [sys.executable, str(TOOLS / "sync_profile_engine.py"),
         "--source", str(source)], check=True)


def _verify_sync(source: Path) -> None:
    subprocess.run(
        [sys.executable, str(TOOLS / "sync_profile_engine.py"),
         "--source", str(source), "--check"], check=True)


def update_refs(commit: str) -> None:
    refs = read_refs()
    if len(refs) != 4:
        raise SystemExit(f"expected 4 pinned refs, found {len(refs)}")
    old = set(refs)
    if len(old) != 1:
        raise SystemExit(f"pinned refs disagree: {sorted(old)}")
    for path in PIN_FILES:
        text = path.read_text(encoding="utf-8")
        path.write_text(
            REF_RE.sub(lambda match: f"{match.group(1)}{commit}"
                       f"{match.group(3)}", text), encoding="utf-8")


def verify_pin(cloud: Path, commit: str) -> None:
    validate_commit(cloud, commit, "origin/main")
    refs = read_refs()
    if set(refs) != {commit}:
        raise SystemExit(f"pinned refs do not match {commit}: {refs}")
    upstream = (ROOT / SHARED_PREFIX / "UPSTREAM.md").read_text(
        encoding="utf-8")
    if f"Pinned commit: `{commit}`." not in upstream:
        raise SystemExit("UPSTREAM.md does not name the pinned commit")
    temp, source = _worktree(cloud, commit)
    try:
        _verify_sync(source)
    finally:
        subprocess.run(
            ["git", "-C", str(cloud), "worktree", "remove", "--force",
             str(source)], check=False, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
        temp.cleanup()


def apply_pin(cloud: Path, commit: str) -> None:
    validate_commit(cloud, commit, "origin/main")
    temp, source = _worktree(cloud, commit)
    try:
        _sync(source)
    finally:
        subprocess.run(
            ["git", "-C", str(cloud), "worktree", "remove", "--force",
             str(source)], check=False, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
        temp.cleanup()
    update_refs(commit)
    verify_pin(cloud, commit)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--commit", help="cloud merge commit to pin")
    source.add_argument("--cloud-pr", type=int,
                        help="merged cloud PR whose merge commit to pin")
    parser.add_argument("--repo", default=DEFAULT_CLOUD_REPO,
                        help="cloud GitHub repository for --cloud-pr")
    parser.add_argument("--cloud", type=Path,
                        default=ROOT.parent / "meross-cloud")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.apply and args.verify:
        parser.error("choose --apply or --verify")
    if args.apply or args.verify:
        if not args.commit and not args.cloud_pr:
            parser.error("--commit or --cloud-pr is required")
        if args.cloud_pr is not None:
            commit = resolve_cloud_pr(args.cloud_pr, args.repo)
        else:
            commit = args.commit
        if args.apply:
            apply_pin(args.cloud.resolve(), commit)
            print(f"PIN-APPLIED {commit}")
        else:
            verify_pin(args.cloud.resolve(), commit)
            print(f"PIN-VERIFIED {commit}")
        return 0
    if args.cloud_pr is not None:
        parser.error("--cloud-pr requires --apply or --verify")
    shared = classify_paths(changed_paths(args.base, args.head))
    if shared:
        print("PIN-REQUIRED")
        for path in shared:
            print(f"  {path}")
        return 0
    print("NO-PIN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
