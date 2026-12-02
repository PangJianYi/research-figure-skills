"""Installed, immutable runtime resources shipped in wheels."""

from __future__ import annotations

from collections.abc import Iterator
from importlib.resources import as_file, files
from pathlib import Path
from typing import Any

import yaml

ROOT = files(__name__)


def resource_path(*parts: str) -> Path:
    target = ROOT.joinpath(*parts)
    with as_file(target) as path:
        return Path(path)


def iter_profiles() -> Iterator[dict[str, Any]]:
    data = yaml.safe_load(ROOT.joinpath("profiles.yaml").read_text(encoding="utf-8"))
    yield from data.get("profiles", [])


def read_source_registry() -> dict[str, Any]:
    return yaml.safe_load(ROOT.joinpath("sources.yaml").read_text(encoding="utf-8"))


def iter_bundled_skills() -> Iterator[tuple[str, str]]:
    """Yield ``(skill_name, skill_md_text)`` for the packaged skill."""
    skill_md = ROOT.joinpath("skill", "SKILL.md")
    if skill_md.is_file():
        yield "research-figure", skill_md.read_text(encoding="utf-8")


def iter_bundled_skill_files() -> Iterator[tuple[str, str, bytes]]:
    """Yield ``(skill_name, relative_posix_path, raw_bytes)`` for all packaged skill files."""
    skill_root = ROOT.joinpath("skill")
    if not skill_root.is_dir():
        return
    base = Path(str(skill_root))
    for node in sorted(skill_root.rglob("*"), key=lambda p: str(p)):
        if node.is_file():
            yield "research-figure", Path(str(node)).relative_to(base).as_posix(), node.read_bytes()


def selftest_fixture() -> dict[str, Any]:
    return yaml.safe_load(ROOT.joinpath("selftest.yaml").read_text(encoding="utf-8"))
