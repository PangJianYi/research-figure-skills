#!/usr/bin/env python3
"""Repository consistency checks and resource synchronization."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DEST = ROOT / "src/research_figures/resources/skill"
LICENSE_TARGETS = (
    ROOT / "packages/npm/cli/LICENSE",
    ROOT / "packages/npm/platforms/linux-x64/LICENSE",
)


def _python_to_npm(version: str) -> str:
    match = re.fullmatch(r"(\d+\.\d+\.\d+)(?:(a|b|rc)(\d+))?", version)
    if match is None:
        raise SystemExit(f"unsupported Python release version: {version}")
    base, phase, serial = match.groups()
    if phase is None:
        return base
    npm_phase = {"a": "alpha", "b": "beta", "rc": "rc"}[phase]
    return f"{base}-{npm_phase}.{serial}"


def check_versions() -> None:
    release = tomllib.loads((ROOT / "release.toml").read_text(encoding="utf-8"))["release"]
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    packages = [ROOT / "packages/npm/cli/package.json"] + sorted(
        (ROOT / "packages/npm/platforms").glob("*/package.json")
    )
    failures: list[str] = []
    if pyproject["version"] != release["python_version"]:
        failures.append("pyproject.toml")
    if json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"] != release["npm_version"]:
        failures.append("package.json")
    for pkg in packages:
        if json.loads(pkg.read_text(encoding="utf-8"))["version"] != release["npm_version"]:
            failures.append(str(pkg.relative_to(ROOT)))
    if release["npm_version"] != _python_to_npm(release["python_version"]):
        failures.append("release.toml python/npm mapping")
    if release["git_tag"] != f"v{release['npm_version']}":
        failures.append("release.toml git_tag")
    if failures:
        raise SystemExit("version mismatch: " + ", ".join(failures))
    print(f"PASS versions (Python={release['python_version']}, npm={release['npm_version']}, tag={release['git_tag']})")


def check_case_collisions() -> None:
    paths = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    seen: dict[str, str] = {}
    bad = []
    for p in paths:
        key = p.casefold()
        if key in seen:
            bad.append((seen[key], p))
        seen[key] = p
    if bad:
        raise SystemExit(f"case collisions: {bad}")
    print("PASS case collisions")


def _desired_skill_files() -> dict[str, bytes]:
    files: dict[str, bytes] = {"SKILL.md": (ROOT / "SKILL.md").read_bytes()}
    for rule in sorted((ROOT / "rules").glob("*.md")):
        files[f"rules/{rule.name}"] = rule.read_bytes()
    return files


def sync_or_check_skill(sync: bool) -> None:
    desired = _desired_skill_files()
    existing = (
        {
            p.relative_to(SKILL_DEST).as_posix(): p
            for p in sorted(SKILL_DEST.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts
        }
        if SKILL_DEST.is_dir()
        else {}
    )
    mismatches: list[str] = []
    for rel, raw in desired.items():
        dst = SKILL_DEST / rel
        if not dst.is_file() or dst.read_bytes() != raw:
            mismatches.append(f"out-of-sync: {dst.relative_to(ROOT)}")
            if sync:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(raw)
    for rel, dst in existing.items():
        if rel not in desired:
            mismatches.append(f"stale: {dst.relative_to(ROOT)}")
            if sync:
                dst.unlink()
    if sync and SKILL_DEST.is_dir():
        for directory in sorted(SKILL_DEST.rglob("*"), reverse=True):
            if directory.is_dir() and not any(directory.iterdir()):
                shutil.rmtree(directory)
    if mismatches and not sync:
        print("Skill bundle out of sync (run `python scripts/check.py --sync`):", *mismatches, sep="\n", file=sys.stderr)
        raise SystemExit(1)
    print("PASS skill bundle sync")


def sync_or_check_licenses(sync: bool) -> None:
    source = (ROOT / "LICENSE").read_bytes()
    mismatches = [t for t in LICENSE_TARGETS if not t.is_file() or t.read_bytes() != source]
    if mismatches and not sync:
        raise SystemExit("npm LICENSE copies out of sync: " + ", ".join(map(str, mismatches)))
    if sync:
        for target in mismatches:
            target.write_bytes(source)
    print("PASS license sync")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sync", action="store_true", help="Synchronize wheel skill bundle and npm LICENSE copies.")
    args = parser.parse_args()
    sync_or_check_skill(args.sync)
    sync_or_check_licenses(args.sync)
    check_versions()
    check_case_collisions()


if __name__ == "__main__":
    main()
