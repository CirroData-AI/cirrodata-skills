#!/usr/bin/env python3
"""Detect documentation and tag drift after a product release."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

try:
    from scripts.validate_script_versions import validate as validate_script_versions
except ImportError:
    from validate_script_versions import validate as validate_script_versions  # type: ignore

VERSION = "2026-10-21-v2-current-document-inventory"


def git(root: Path, *args: str) -> tuple[int, str]:
    result = subprocess.run(["git", "-C", str(root), *args], text=True, capture_output=True, check=False)
    return result.returncode, result.stdout.strip()


def validate(root: Path, *, require_tag: bool = False) -> list[str]:
    errors = list(validate_script_versions(root))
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
    inventory = root / 'docs/current-operator-docs.json'
    if not inventory.is_file():
        errors.append('current operator document inventory is missing')
    if inventory.exists():
        try:
            declaration = json.loads(inventory.read_text())
            if declaration.get('schema_version') != 'cirrodata.current-operator-docs/v1':
                raise ValueError('unsupported current operator document inventory')
            entries = declaration['documents']
            if not isinstance(entries, list) or not entries:
                raise ValueError('current operator document inventory is empty')
            seen = set()
            for entry in entries:
                relative, release = entry['path'], entry['release']
                path = root / relative
                if (Path(relative).is_absolute() or '..' in Path(relative).parts or path.suffix != '.md'
                        or relative in seen or path.is_symlink() or not path.resolve().is_relative_to(root.resolve())):
                    raise ValueError('duplicate or unsafe current operator document')
                seen.add(relative)
                if entry['status'] != 'released':
                    raise ValueError('current operator document must declare its released source')
                content = path.read_text()
                ref_rc, ref_commit = git(root, 'rev-list', '-n', '1', f'v{release}')
                state = re.search(r'(?m)^(?:当前状态|状态|Status)[:：]\s*`([^`]+)`', content)
                if ref_rc or not state or state.group(1) != 'released' or f'v{release}@{ref_commit}' not in content:
                    errors.append(f'current operator document state/tag drift: {relative}')
        except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
            errors.append('invalid current operator document inventory: ' + str(exc))
    for name in ('scope-freeze', 'release-acceptance', 'release-notes'):
        path = root / f'docs/v{product_version}-{name}.md'
        content = path.read_text() if path.is_file() else ''
        state = re.search(r'(?m)^(?:当前状态|状态|Status)[:：]\s*`([^`]+)`', content)
        if not state or state.group(1) != 'released' or binding not in content:
            errors.append(f'current release document state/tag drift: {path.relative_to(root)}')
    versions = root / 'VERSIONS.md'
    if not versions.is_file() or f'| {product_version} | released stable |' not in versions.read_text():
        errors.append('VERSIONS.md current product status does not match released VERSION')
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
