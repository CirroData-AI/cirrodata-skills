#!/usr/bin/env python3
"""Validate a CirroData wheel or an installed control-plane bundle."""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path, PurePosixPath


VERSION = "2026-08-13-v1-release-bundle-contract"
REQUIRED_BUNDLE_PATHS = {
    "Makefile",
    "README.md",
    "skills/skill-product.yaml",
    "skills/doris-repair-cycle/SKILL.md",
    "skills/doris-candidate-patch/SKILL.md",
    "scripts/candidate_cycle.py",
    "scripts/validate_skill_product.py",
    "schemas/patch-verification-v3.schema.json",
    "knowledge-map/release-policy.yaml",
    "workflows/patch-ready-flow.md",
}
FORBIDDEN_PARTS = {
    ".git",
    ".generated",
    ".skill-runs",
    ".venv",
    "__pycache__",
    "site-packages",
    "tests",
}


def forbidden(path: PurePosixPath) -> bool:
    return any(part in FORBIDDEN_PARTS or part == ".DS_Store" for part in path.parts) or path.suffix in {".pyc", ".pyo"}


def validate_entries(entries: set[str], bundle_prefix: str) -> list[str]:
    errors: list[str] = []
    bundle_entries = {
        name[len(bundle_prefix) :]
        for name in entries
        if name.startswith(bundle_prefix) and not name.endswith("/")
    }
    missing = sorted(REQUIRED_BUNDLE_PATHS - bundle_entries)
    if missing:
        errors.append("missing required bundle files: " + ", ".join(missing))
    bad = sorted(name for name in entries if forbidden(PurePosixPath(name)))
    if bad:
        errors.append("forbidden paths in release bundle: " + ", ".join(bad[:20]))
    if not any(re.fullmatch(r"cirrodata_skills/cli\.py", name) for name in entries):
        errors.append("wheel is missing cirrodata_skills/cli.py")
    if not any(name.endswith(".dist-info/entry_points.txt") for name in entries):
        errors.append("wheel is missing CLI entry point metadata")
    return errors


def validate_wheel(path: Path) -> tuple[list[str], dict]:
    if not path.is_file() or path.suffix != ".whl":
        return [f"not a wheel file: {path}"], {}
    with zipfile.ZipFile(path) as archive:
        entries = set(archive.namelist())
    prefixes = sorted(
        {
            name[: name.index("share/cirrodata-skills/") + len("share/cirrodata-skills/")]
            for name in entries
            if "share/cirrodata-skills/" in name
        }
    )
    if len(prefixes) != 1:
        return [f"expected one control-plane bundle prefix, found {prefixes}"], {"entry_count": len(entries)}
    errors = validate_entries(entries, prefixes[0])
    return errors, {"entry_count": len(entries), "bundle_prefix": prefixes[0]}


def validate_root(path: Path) -> tuple[list[str], dict]:
    root = path.resolve()
    entries = {
        file.relative_to(root).as_posix()
        for file in root.rglob("*")
        if file.is_file()
    }
    missing = sorted(REQUIRED_BUNDLE_PATHS - entries)
    errors = ["missing required bundle files: " + ", ".join(missing)] if missing else []
    bad = sorted(name for name in entries if forbidden(PurePosixPath(name)))
    if bad:
        errors.append("forbidden paths in installed bundle: " + ", ".join(bad[:20]))
    return errors, {"entry_count": len(entries), "root": str(root)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--wheel", type=Path)
    group.add_argument("--root", type=Path)
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0
    errors, details = validate_wheel(args.wheel) if args.wheel else validate_root(args.root)
    report = {
        "version": VERSION,
        "status": "passed" if not errors else "blocked",
        "errors": errors,
        **details,
    }
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Release bundle valid: {details.get('entry_count', 0)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
