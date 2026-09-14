#!/usr/bin/env python3
"""Detect documentation and tag drift after a product release."""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

try:
    from scripts.validate_script_versions import validate as validate_script_versions
except ImportError:
    from validate_script_versions import validate as validate_script_versions  # type: ignore

VERSION = "2026-09-14-v1-post-release-consistency"


def git(root: Path, *args: str) -> tuple[int, str]:
    result = subprocess.run(["git", "-C", str(root), *args], text=True, capture_output=True, check=False)
    return result.returncode, result.stdout.strip()


def validate(root: Path, *, require_tag: bool = False) -> list[str]:
    errors = validate_script_versions(root)
    product_version = (root / "VERSION").read_text(encoding="utf-8").strip()
    tag = f"v{product_version}"
    tag_rc, tag_commit = git(root, "rev-list", "-n", "1", tag)
    tagged = tag_rc == 0 and bool(tag_commit)
    if require_tag and not tagged:
        errors.append(f"release tag is missing: {tag}")
    if not tagged:
        return errors
    ancestor_rc, _ = git(root, "merge-base", "--is-ancestor", tag, "HEAD")
    if ancestor_rc:
        errors.append(f"release tag {tag} is not an ancestor of current HEAD")
    if f"当前稳定版本为 **{product_version}**" not in (root / "README.md").read_text(encoding="utf-8"):
        errors.append("README current stable version does not match VERSION")
    if f"currently `{product_version}`" not in (root / "CLAUDE.md").read_text(encoding="utf-8"):
        errors.append("CLAUDE.md current product version does not match VERSION")
    binding = f"{tag}@{tag_commit}"
    released_docs = [p for p in (root / "docs").glob("*.md") if "`released`" in p.read_text(encoding="utf-8")]
    if not any(binding in path.read_text(encoding="utf-8") for path in released_docs):
        errors.append("no released scope/acceptance document binds the tag to its release commit")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--require-tag", action="store_true")
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0
    errors = validate(args.root.resolve(), require_tag=args.require_tag)
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        return 1
    print("Post-release documentation and tag state are consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
