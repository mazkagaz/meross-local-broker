#!/usr/bin/env python3
"""Run the local checks whose failures used to surface only in CI.

The pre-push hook calls this script. It covers the generated documentation,
translation hashes, profile linting and the cross-repo profile fixtures/pin.
Use ``--fix`` for the generated documentation and ``--sync-fixtures`` after a
broker profile change; the pin itself is updated only after the broker commit
exists.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
PROFILES = (ROOT / "meross_local_broker" / "rootfs" / "opt" /
            "custom_broker" / "device_profiles")
CLOUD = Path(os.environ.get(
    "MEROSS_CLOUD_REPO", ROOT.parent / "meross-cloud"))
PAIRER = Path(os.environ.get(
    "MEROSS_PAIRER_REPO", ROOT.parent / "meross-local-pairer"))
PIN_RE = re.compile(r"^\s*ref:\s*([0-9a-f]{40})\s*$", re.MULTILINE)


def run(args: list[str], *, capture: bool = False) -> subprocess.CompletedProcess:
    command = [sys.executable, *args]
    print("$ " + " ".join(str(part) for part in command))
    return subprocess.run(
        command, cwd=ROOT, check=not capture,
        text=True, capture_output=capture,
    )


def run_external(repo: Path, script: Path, args: list[str]) -> None:
    command = [sys.executable, str(script), *args]
    print("$ " + " ".join(command))
    subprocess.run(command, cwd=repo, check=True)


def docs_checks(fix: bool) -> None:
    support = ["tools/generate_support.py", "--write" if fix else "--check"]
    summary = ["tools/generate_support_summary.py",
               "--write" if fix else "--check"]
    if not (CLOUD.is_dir() and PAIRER.is_dir()):
        summary += ["--only", "broker"]
    translations = ["tools/check_docs_translations.py",
                    "--update" if fix else "--check"]
    versions = ["tools/generate_versions.py",
                "--write" if fix else "--check", "--only", "broker"]
    if CLOUD.is_dir():
        versions += ["--cloud-root", str(CLOUD)]
    if PAIRER.is_dir():
        versions += ["--pairer-root", str(PAIRER)]
    run(support)
    run(summary)
    run(translations)
    if CLOUD.is_dir() or PAIRER.is_dir():
        run(versions)
    run(["tools/check_options_docs.py"])
    run(["tools/check_json_schemas.py"])
    run(["tools/check_device_fixtures.py"])
    run(["tools/check_docker_heredocs.py"])
    run(["tools/generate_engine_manifest.py", "--check"])
    if CLOUD.is_dir() and PAIRER.is_dir():
        run(["tools/check_compat_tables.py",
             "--broker-root", str(ROOT),
             "--cloud-root", str(CLOUD),
             "--pairer-root", str(PAIRER)])
    for repo in (CLOUD, PAIRER):
        translator = repo / "tools" / "check_docs_translations.py"
        if translator.is_file():
            run_external(repo, translator,
                         ["--update" if fix else "--check"])


def profile_checks(sync_fixtures: bool) -> None:
    if PROFILES.is_dir():
        run([str(PROFILES.parent / "profile_lint.py"), str(PROFILES)])
    if not CLOUD.is_dir():
        print("preflight: cloud clone not found; freshness check skipped")
        return
    fixtures = CLOUD / "tests" / "fixtures" / "profiles"
    if not fixtures.is_dir():
        print("preflight: cloud fixtures not found; cross-repo checks skipped")
        return
    mismatched = []
    for fixture in sorted(fixtures.glob("*.yaml")):
        source = PROFILES / fixture.name
        if not source.is_file():
            continue
        if fixture.read_bytes() == source.read_bytes():
            continue
        mismatched.append(fixture.name)
        if sync_fixtures:
            fixture.write_bytes(source.read_bytes())
            print(f"preflight: synced {fixture}")
    if sync_fixtures and not mismatched:
        print("preflight: cloud fixtures already in sync")
    elif mismatched:
        raise SystemExit(
            "cloud profile fixtures differ from the broker profiles: "
            + ", ".join(mismatched)
            + "\nRun tools/preflight.py --sync-fixtures after committing the "
              "broker profile, then update the cloud pin.")
    pin_checks(fixtures)
    run(["tools/profile_engine_pin.py", "--freshness", "--cloud", str(CLOUD)])


def pin_checks(fixtures: Path) -> None:
    workflows = sorted((CLOUD / ".github" / "workflows").glob("*.yaml"))
    pins = set()
    for workflow in workflows:
        pins.update(PIN_RE.findall(workflow.read_text(encoding="utf-8")))
    if not pins:
        print("preflight: no broker pin found in cloud workflows")
        return
    for pin in sorted(pins):
        exists = subprocess.run(
            ["git", "-C", str(ROOT), "cat-file", "-e", f"{pin}^{{commit}}"],
            capture_output=True,
        ).returncode == 0
        if not exists:
            raise SystemExit(
                f"cloud pin {pin[:10]} is not available in the broker clone; "
                "fetch the broker commit before pushing")
        stale = []
        for fixture in sorted(fixtures.glob("*.yaml")):
            relative = (PROFILES / fixture.name).relative_to(ROOT)
            source = subprocess.run(
                ["git", "-C", str(ROOT), "show", f"{pin}:{relative}"],
                capture_output=True,
            )
            if source.returncode != 0:
                continue
            if source.stdout != fixture.read_bytes():
                stale.append(fixture.name)
        if stale:
            raise SystemExit(
                f"cloud pin {pin[:10]} does not contain the current profile "
                "fixtures: " + ", ".join(stale)
                + "\nUpdate the pin in the cloud workflows after the broker "
                  "profile commit is pushed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fix", action="store_true",
                        help="regenerate docs and translation hashes")
    parser.add_argument("--sync-fixtures", action="store_true",
                        help="copy matching broker profiles into cloud fixtures")
    parser.add_argument("--skip-cross-repo", action="store_true",
                        help="skip profile and cloud-pin checks")
    args = parser.parse_args()
    try:
        docs_checks(args.fix)
        if not args.skip_cross_repo:
            profile_checks(args.sync_fixtures)
    except subprocess.CalledProcessError as error:
        print(f"preflight: FAILED ({error.cmd[-1]})", file=sys.stderr)
        return 1
    print("preflight: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
