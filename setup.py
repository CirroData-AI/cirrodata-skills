"""Build a wheel containing the complete CirroData control-plane bundle."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from setuptools import setup


ROOT = Path(__file__).resolve().parent
BUNDLE_ROOT = Path("share/cirrodata-skills")
BUNDLE_DIRS = (
    "docs",
    "examples",
    "knowledge-map",
    "release",
    "schemas",
    "scripts",
    "skills",
    "workflows",
)
TOP_LEVEL_FILES = ("Makefile", "README.md", "VERSIONS.md", "VERSION", "CHANGELOG.md")
IGNORED_PARTS = {".DS_Store", "__pycache__"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}


def included(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    return (
        not any(part in IGNORED_PARTS or part.startswith(".") for part in relative.parts)
        and path.suffix not in IGNORED_SUFFIXES
    )


def bundle_data_files() -> list[tuple[str, list[str]]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for name in TOP_LEVEL_FILES:
        path = ROOT / name
        if not path.is_file():
            raise RuntimeError(f"required bundle file is missing: {path}")
        grouped[str(BUNDLE_ROOT)].append(str(path.relative_to(ROOT)))
    for directory in BUNDLE_DIRS:
        base = ROOT / directory
        if not base.is_dir():
            raise RuntimeError(f"required bundle directory is missing: {base}")
        for path in sorted(base.rglob("*")):
            if path.is_file() and included(path):
                destination = BUNDLE_ROOT / path.relative_to(ROOT).parent
                grouped[str(destination)].append(str(path.relative_to(ROOT)))
    return sorted((destination, files) for destination, files in grouped.items())


setup(
    version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
    data_files=bundle_data_files(),
)
