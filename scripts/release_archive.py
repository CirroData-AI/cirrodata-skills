#!/usr/bin/env python3
"""Build and validate a deterministic CirroData release archive."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import tarfile
from pathlib import Path

try:
    from .validate_release_bundle import validate_manifest, validate_wheel
except ImportError:
    from validate_release_bundle import validate_manifest, validate_wheel


VERSION = "2026-08-24-v2-versioned-release-archive"
ROOT = Path(__file__).resolve().parents[1]
DOCUMENT_PATHS = (
    "CHANGELOG.md",
    "docs/compatibility-matrix.md",
    "docs/release-checklist.md",
    "docs/release-operator-runbook.md",
    "release/team-trial-plan.yaml",
)
EVIDENCE_DOCUMENT_NAMES = (
    "SHA256SUMS",
    "team-trial-release-gate-report.json",
)


def document_paths(root: Path) -> tuple[str, ...]:
    product_version = (root / "VERSION").read_text(encoding="utf-8").strip()
    evidence_root = f"release/evidence/{product_version}"
    return DOCUMENT_PATHS + tuple(f"{evidence_root}/{name}" for name in EVIDENCE_DOCUMENT_NAMES)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def add_bytes(archive: tarfile.TarFile, name: str, content: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(content)
    info.mode = 0o644
    info.mtime = 0
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    archive.addfile(info, io.BytesIO(content))


def expected_members(wheel: Path, root: Path) -> set[str]:
    return {wheel.name, "release-manifest.json", *document_paths(root)}


def build_archive(wheel: Path, manifest: Path, root: Path, output: Path, checksums: Path) -> None:
    wheel_errors, details = validate_wheel(wheel)
    errors = wheel_errors + validate_manifest(manifest, wheel, details.get("product_version", ""))
    if errors:
        raise ValueError("; ".join(errors))
    files: dict[str, bytes] = {
        wheel.name: wheel.read_bytes(),
        "release-manifest.json": manifest.read_bytes(),
    }
    for relative in document_paths(root):
        source = root / relative
        if not source.is_file():
            raise ValueError(f"release document is missing: {source}")
        files[relative] = source.read_bytes()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as archive:
                for name in sorted(files):
                    add_bytes(archive, name, files[name])
    checksum_targets = (wheel, manifest, output)
    checksums.write_text(
        "".join(f"{sha256(path)}  {path.name}\n" for path in checksum_targets),
        encoding="utf-8",
    )


def read_checksums(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            raise ValueError(f"invalid checksum line: {line!r}")
        digest, name = parts
        result[name.strip()] = digest
    return result


def validate_archive(
    wheel: Path,
    manifest: Path,
    archive_path: Path,
    checksums: Path,
    root: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    if not archive_path.is_file() or not checksums.is_file():
        return ["release archive or checksum file is missing"]
    try:
        with tarfile.open(archive_path, "r:gz") as archive:
            members = {member.name for member in archive.getmembers() if member.isfile()}
            archive_root = root if root is not None else ROOT
            expected = expected_members(wheel, archive_root)
            if members != expected:
                errors.append(f"release archive members differ: expected={sorted(expected)}, actual={sorted(members)}")
            wheel_member = archive.extractfile(wheel.name)
            manifest_member = archive.extractfile("release-manifest.json")
            if wheel_member is None or wheel_member.read() != wheel.read_bytes():
                errors.append("archived wheel does not match release wheel")
            if manifest_member is None or manifest_member.read() != manifest.read_bytes():
                errors.append("archived release manifest does not match source manifest")
            if root is not None:
                for relative in document_paths(root):
                    document_member = archive.extractfile(relative)
                    source = root / relative
                    if document_member is None or not source.is_file() or document_member.read() != source.read_bytes():
                        errors.append(f"archived release document does not match source: {relative}")
    except (OSError, tarfile.TarError, KeyError) as exc:
        return [f"cannot read release archive: {exc}"]
    try:
        recorded = read_checksums(checksums)
    except (OSError, ValueError) as exc:
        return errors + [f"cannot read release checksums: {exc}"]
    for path in (wheel, manifest, archive_path):
        if recorded.get(path.name) != sha256(path):
            errors.append(f"checksum mismatch for {path.name}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "validate"):
        command = subparsers.add_parser(name)
        command.add_argument("--wheel", required=True, type=Path)
        command.add_argument("--manifest", required=True, type=Path)
        command.add_argument("--archive", required=True, type=Path)
        command.add_argument("--checksums", required=True, type=Path)
        command.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.command == "build":
        try:
            build_archive(args.wheel, args.manifest, args.root, args.archive, args.checksums)
        except ValueError as exc:
            print(f"ERROR: {exc}")
            return 1
        print(f"Release archive written: {args.archive}")
        print(f"Release checksums written: {args.checksums}")
        return 0
    errors = validate_archive(args.wheel, args.manifest, args.archive, args.checksums, args.root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Release archive valid: {args.archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
