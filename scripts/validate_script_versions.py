#!/usr/bin/env python3
"""Keep the script version inventory complete and synchronized."""
from __future__ import annotations

import argparse
import re
from pathlib import Path


VERSION = "2026-09-09-v1-complete-script-inventory"
VERSION_RE = re.compile(r'^(?:VERSION|SCRIPT_VERSION)\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)
ROW_RE = re.compile(r'^\| `([^`]+\.py)` \| `([^`]+)` \|', re.MULTILINE)


def script_versions(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in sorted((root / "scripts").glob("*.py")):
        match = VERSION_RE.search(path.read_text(encoding="utf-8"))
        if match:
            result[path.name] = match.group(1)
    return result


def documented_versions(path: Path) -> tuple[dict[str, str], list[str]]:
    rows = ROW_RE.findall(path.read_text(encoding="utf-8"))
    versions: dict[str, str] = {}
    duplicates: list[str] = []
    for name, version in rows:
        if name in versions:
            duplicates.append(name)
        versions[name] = version
    return versions, duplicates


def validate(root: Path) -> list[str]:
    actual = script_versions(root)
    errors: list[str] = []
    inventories: dict[str, dict[str, str]] = {}
    for relative in ("scripts/VERSIONS.md", "scripts/VERSIONS.zh-CN.md"):
        path = root / relative
        documented, duplicates = documented_versions(path)
        inventories[relative] = documented
        for name in duplicates:
            errors.append(f"{relative}: duplicate script row: {name}")
        for name in sorted(set(actual) - set(documented)):
            errors.append(f"{relative}: missing script row: {name}")
        for name in sorted(set(documented) - set(actual)):
            errors.append(f"{relative}: row has no versioned script: {name}")
        for name in sorted(set(actual) & set(documented)):
            if actual[name] != documented[name]:
                errors.append(f"{relative}: {name} declares {documented[name]}, actual={actual[name]}")
    if inventories["scripts/VERSIONS.md"] != inventories["scripts/VERSIONS.zh-CN.md"]:
        errors.append("English and Chinese script inventories differ")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0
    errors = validate(Path(args.root).expanduser().resolve())
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Script version inventory valid: {len(script_versions(Path(args.root).resolve()))} scripts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
