#!/usr/bin/env python3
"""Release build, wheel smoke, Linux PyApp launcher, npm packing, and dry-run verification."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PYAPP_VERSION = "0.29.0"
NPM_PACKAGES = ("@yhyb24p/research-figure-linux-x64", "@yhyb24p/research-figure")


def _release() -> dict[str, str]:
    return tomllib.loads((ROOT / "release.toml").read_text(encoding="utf-8"))["release"]


def cmd_wheel() -> None:
    wheel = next(DIST.glob("research_figure_skills-*-py3-none-any.whl"), None)
    if wheel is None:
        raise SystemExit("wheel is missing; run `uv build --no-sources` first")
    with tempfile.TemporaryDirectory(prefix="rfig-wheel-") as temp:
        base = Path(temp)
        venv = base / "venv"
        env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "VIRTUAL_ENV"}}
        subprocess.run(["uv", "venv", str(venv)], cwd=base, env=env, check=True)
        python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        rfig = venv / ("Scripts/rfig.exe" if os.name == "nt" else "bin/rfig")
        subprocess.run(["uv", "pip", "install", "--python", str(python), str(wheel)], cwd=base, env=env, check=True)
        for cmd in ([str(rfig), "policy", "list"], [str(rfig), "doctor", "--json"], [str(rfig), "self-test"]):
            subprocess.run(cmd, cwd=base, env=env, check=True)
    print("PASS wheel clean-install")


def cmd_native(target_platform: str) -> None:
    if target_platform != "linux-x64" or platform.system() != "Linux" or platform.machine() != "x86_64":
        raise SystemExit("native builder supports only Linux x64")
    version = _release()["python_version"]
    wheel = DIST / f"research_figure_skills-{version}-py3-none-any.whl"
    if not wheel.is_file():
        raise SystemExit(f"release wheel is missing: {wheel}")
    manifests = sorted(Path.home().glob(f".cargo/registry/src/*/pyapp-{PYAPP_VERSION}/Cargo.toml"))
    if len(manifests) != 1:
        raise SystemExit(f"PyApp {PYAPP_VERSION} source missing; install with cargo first")
    target = ROOT / "build" / "pyapp-target"
    env = os.environ | {
        "PYAPP_PROJECT_PATH": str(wheel),
        "PYAPP_EXEC_SPEC": "research_figures.cli:main",
        "PYAPP_PYTHON_VERSION": "3.12",
        "CARGO_TARGET_DIR": str(target),
    }
    subprocess.run(["cargo", "build", "--release", "--manifest-path", str(manifests[0])], cwd=ROOT, env=env, check=True)
    binary = target / "release" / "pyapp"
    output = DIST / "native" / target_platform / "rfig"
    output.parent.mkdir(parents=True, exist_ok=True)
    staged = output.with_name(f".{output.name}.new")
    shutil.copy2(binary, staged)
    os.replace(staged, output)
    output.chmod(0o755)
    manifest = {
        "release_version": version,
        "python_distribution": "CPython 3.12 (PyApp managed)",
        "wheel_filename": wheel.name,
        "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "build_platform": f"{platform.system().lower()}-{platform.machine()}",
        "pyapp_version": PYAPP_VERSION,
        "project_source": "embedded local wheel via PYAPP_PROJECT_PATH",
        "entry_point": "research_figures.cli:main",
    }
    (output.parent / "launcher-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(output)


def cmd_npm() -> None:
    native = DIST / "native" / "linux-x64"
    platform_dir = ROOT / "packages" / "npm" / "platforms" / "linux-x64"
    npm_dist = DIST / "npm"
    launcher, manifest_file = native / "rfig", native / "launcher-manifest.json"
    if not launcher.is_file() or not manifest_file.is_file():
        raise SystemExit("build native launcher before npm packaging")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    if manifest.get("project_source") != "embedded local wheel via PYAPP_PROJECT_PATH":
        raise SystemExit("launcher must embed local project wheel")
    dest = platform_dir / "bin" / "rfig"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(launcher, dest)
    dest.chmod(0o755)
    shutil.copy2(manifest_file, platform_dir / "launcher-manifest.json")

    npm_dist.mkdir(parents=True, exist_ok=True)
    for stale in npm_dist.glob("*.tgz"):
        stale.unlink()
    summaries = []
    for pkg in NPM_PACKAGES:
        res = subprocess.run(
            ["npm", "pack", "--workspace", pkg, "--pack-destination", str(npm_dist), "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        summary = json.loads(res.stdout)
        summaries.append(summary[0])
    (npm_dist / "npm-pack-summary.json").write_text(json.dumps(summaries, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summaries, indent=2, sort_keys=True))


def cmd_verify() -> None:
    rel = _release()
    npm_ver = rel["npm_version"]
    npm_dir = DIST / "npm"
    tarballs = [npm_dir / f"{n.removeprefix('@').replace('/', '-')}-{npm_ver}.tgz" for n in NPM_PACKAGES]
    for path, name in zip(tarballs, NPM_PACKAGES, strict=True):
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"missing npm tarball: {path}")
        with tarfile.open(path, "r:gz") as archive:
            meta = json.load(archive.extractfile("package/package.json"))  # type: ignore[arg-type]
        if meta.get("name") != name or meta.get("version") != npm_ver:
            raise SystemExit(f"npm metadata mismatch in {path}")
    with tempfile.TemporaryDirectory(prefix="rfig-npm-smoke-") as temp:
        base = Path(temp)
        subprocess.run(["npm", "install", "--no-audit", "--no-fund", *map(str, tarballs)], cwd=base, check=True)
        launcher = base / "node_modules" / ".bin" / "rfig"
        env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "VIRTUAL_ENV"}}
        for args in (("--version",), ("doctor", "--json"), ("self-test",)):
            subprocess.run([str(launcher), *args], cwd=base, env=env, check=True)
    artifacts = sorted(
        p for p in DIST.rglob("*")
        if p.is_file()
        and not p.name.startswith(".")
        and p.name not in {"checksums.json", "checksums-sha256.txt", "sbom.spdx.json", "release-manifest.json"}
    )
    checks = [{"path": str(p.relative_to(DIST)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in artifacts]
    (DIST / "checksums.json").write_text(json.dumps({"version": rel["python_version"], "artifacts": checks}, indent=2) + "\n", encoding="utf-8")
    (DIST / "checksums-sha256.txt").write_text("".join(f"{c['sha256']}  {c['path']}\n" for c in checks), encoding="utf-8")
    deps = subprocess.check_output(["uv", "export", "--no-dev", "--no-hashes"], cwd=ROOT, text=True).splitlines()
    (DIST / "sbom.spdx.json").write_text(json.dumps({"spdxVersion": "SPDX-2.3", "name": "research-figure-skills", "packages": deps}, indent=2) + "\n", encoding="utf-8")
    (DIST / "release-manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "1",
                "version": rel["python_version"],
                "git_tag": rel["git_tag"],
                "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                "artifacts": checks,
                "generated_at": datetime.now(UTC).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"PASS release verify ({len(checks)} artifacts)")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("wheel")
    p_native = sub.add_parser("native")
    p_native.add_argument("--platform", default="linux-x64")
    sub.add_parser("npm")
    sub.add_parser("verify")
    args = parser.parse_args()
    if args.cmd == "wheel":
        cmd_wheel()
    elif args.cmd == "native":
        cmd_native(args.platform)
    elif args.cmd == "npm":
        cmd_npm()
    elif args.cmd == "verify":
        cmd_verify()


if __name__ == "__main__":
    main()
