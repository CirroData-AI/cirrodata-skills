#!/usr/bin/env python3
"""Generate the auditable manifest for a CirroData release wheel."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


VERSION = "2026-10-21-v2-candidate-fingerprint"
ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_commit(root: Path) -> str | None:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        text=True,
        capture_output=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def source_dirty(root: Path) -> bool | None:
    result = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain"],
        text=True,
        capture_output=True,
        check=False,
    )
    return bool(result.stdout.strip()) if result.returncode == 0 else None


def build_manifest(wheel: Path, version_file: Path, root: Path) -> dict:
    product_version = version_file.read_text(encoding="utf-8").strip()
    try:
        from cirrodata_skills.release_binding import candidate_binding, binding_digest
    except ModuleNotFoundError:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from cirrodata_skills.release_binding import candidate_binding, binding_digest
    try:
        approval_candidate = candidate_binding(root, root / 'release/team-trial-plan.yaml')
    except (OSError, ValueError, subprocess.TimeoutExpired):
        approval_candidate = {'status': 'unavailable', 'action': 'freeze a tracked release plan in a clean candidate'}
    return {
        "schema_version": "cirrodata.product-release/v1",
        "generator_version": VERSION,
        "product": "cirrodata-skills",
        "product_version": product_version,
        "release_channel": "release_candidate" if "rc" in product_version else "stable",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_commit": source_commit(root),
        "source_dirty": source_dirty(root),
        "approval_candidate": approval_candidate,
        "approval_candidate_sha256": binding_digest(approval_candidate) if 'candidate_commit' in approval_candidate else '',
        "compatibility": "docs/compatibility-matrix.md",
        "release_checklist": "docs/release-checklist.md",
        "artifacts": [
            {
                "filename": wheel.name,
                "size_bytes": wheel.stat().st_size,
                "sha256": sha256(wheel),
            }
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--version-file", type=Path, default=ROOT / "VERSION")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0
    wheel = args.wheel.resolve()
    if not wheel.is_file():
        raise SystemExit(f"ERROR: wheel does not exist: {wheel}")
    manifest = build_manifest(wheel, args.version_file.resolve(), args.root.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Release manifest written: {args.output} ({manifest['artifacts'][0]['sha256']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
