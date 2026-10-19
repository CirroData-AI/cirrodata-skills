#!/usr/bin/env python3
"""Validate a CirroData wheel or an installed control-plane bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from email.parser import Parser
from pathlib import Path, PurePosixPath


VERSION = "2026-10-19-v9-read-only-context-bundle"
REQUIRED_BUNDLE_PATHS = {
    "VERSION",
    "CHANGELOG.md",
    "Makefile",
    "README.md",
    "docs/compatibility-matrix.md",
    "docs/release-checklist.md",
    "docs/release-operator-runbook.md",
    "examples/case-catalog.yaml",
    "release/team-trial-plan.yaml",
    "skills/skill-product.yaml",
    "skills/doris-repair-cycle/SKILL.md",
    "skills/doris-candidate-patch/SKILL.md",
    "scripts/build_release_manifest.py",
    "scripts/candidate_failure_contract.py",
    "scripts/candidate_cycle.py",
    "scripts/release_archive.py",
    "scripts/release_readiness.py",
    "scripts/validate_team_trial.py",
    "scripts/validate_skill_product.py",
    "schemas/patch-verification-v3.schema.json",
    "knowledge-map/release-policy.yaml",
    "knowledge-map/investigation-semantics.yaml",
    "schemas/investigation-semantics.schema.json",
    "schemas/localization-review.schema.json",
    "schemas/read-only-context-request.schema.json",
    "workflows/patch-ready-flow.md",
}
VERSIONED_EVIDENCE_PATHS = {
    "README.md",
    "SHA256SUMS",
}
FORBIDDEN_PARTS = {
    ".git",
    ".generated",
    ".skill-runs",
    ".venv",
    "__pycache__",
    "evaluation",
    "site-packages",
    "tests",
}
FENCED_BLOCK_PATTERN = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
DOCUMENTED_TARGET_PATTERN = re.compile(r"\bmake\s+([a-z][a-z0-9-]*)")
MAKEFILE_TARGET_PATTERN = re.compile(r"^([A-Za-z0-9_.-]+)\s*:(?!=)", re.MULTILINE)
RETIRED_VARIABLES = ("DORIS_REPO",)


def documented_commands(text: str) -> tuple[set[str], set[str]]:
    """Return make targets and retired variables used inside fenced command blocks."""
    targets: set[str] = set()
    variables: set[str] = set()
    for block in FENCED_BLOCK_PATTERN.findall(text):
        targets.update(DOCUMENTED_TARGET_PATTERN.findall(block))
        variables.update(name for name in RETIRED_VARIABLES if f"{name}=" in block)
    return targets, variables


def validate_documented_commands(root: Path) -> list[str]:
    """Reject shipped docs whose example commands name a nonexistent target or retired variable."""
    makefile = root / "Makefile"
    if not makefile.is_file():
        return ["cannot verify documented commands: Makefile is missing"]
    known = set(MAKEFILE_TARGET_PATTERN.findall(makefile.read_text(encoding="utf-8")))
    sources = {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted((root / "workflows").glob("*.md"))
    }
    return documented_command_errors(known, sources)


def documented_command_errors(known_targets: set[str], sources: dict[str, str]) -> list[str]:
    errors: list[str] = []
    for name, text in sorted(sources.items()):
        targets, variables = documented_commands(text)
        for target in sorted(targets - known_targets):
            errors.append(f"{name} documents unknown make target: {target}")
        for variable in sorted(variables):
            errors.append(f"{name} documents retired variable: {variable}")
    return errors


def forbidden(path: PurePosixPath) -> bool:
    return any(part in FORBIDDEN_PARTS or part == ".DS_Store" for part in path.parts) or path.suffix in {".pyc", ".pyo"}


def required_bundle_paths(product_version: str) -> set[str]:
    evidence_root = f"release/evidence/{product_version}"
    return REQUIRED_BUNDLE_PATHS | {
        f"{evidence_root}/{relative}" for relative in VERSIONED_EVIDENCE_PATHS
    }


def validate_entries(entries: set[str], bundle_prefix: str, product_version: str) -> list[str]:
    errors: list[str] = []
    bundle_entries = {
        name[len(bundle_prefix) :]
        for name in entries
        if name.startswith(bundle_prefix) and not name.endswith("/")
    }
    missing = sorted(required_bundle_paths(product_version) - bundle_entries)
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
    with zipfile.ZipFile(path) as archive:
        metadata_paths = sorted(name for name in entries if name.endswith(".dist-info/METADATA"))
        if len(metadata_paths) != 1:
            return [f"expected one wheel METADATA file, found {metadata_paths}"], {"entry_count": len(entries)}
        metadata = Parser().parsestr(archive.read(metadata_paths[0]).decode("utf-8"))
        wheel_version = metadata.get("Version", "")
        bundled_version_path = prefixes[0] + "VERSION"
        bundled_version = (
            archive.read(bundled_version_path).decode("utf-8").strip()
            if bundled_version_path in entries
            else ""
        )
    errors = validate_entries(entries, prefixes[0], bundled_version)
    if not wheel_version or wheel_version != bundled_version:
        errors.append(f"wheel version {wheel_version!r} does not match bundled VERSION {bundled_version!r}")
    return errors, {
        "entry_count": len(entries),
        "bundle_prefix": prefixes[0],
        "product_version": wheel_version,
    }


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_manifest(path: Path, wheel: Path, product_version: str) -> list[str]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read release manifest {path}: {exc}"]
    errors: list[str] = []
    if manifest.get("schema_version") != "cirrodata.product-release/v1":
        errors.append("release manifest has an unsupported schema_version")
    if manifest.get("product_version") != product_version:
        errors.append("release manifest product_version does not match wheel metadata")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != 1 or not isinstance(artifacts[0], dict):
        return errors + ["release manifest must contain exactly one artifact"]
    artifact = artifacts[0]
    if artifact.get("filename") != wheel.name:
        errors.append("release manifest artifact filename does not match wheel")
    if artifact.get("size_bytes") != wheel.stat().st_size:
        errors.append("release manifest artifact size does not match wheel")
    if artifact.get("sha256") != file_sha256(wheel):
        errors.append("release manifest artifact sha256 does not match wheel")
    return errors


def validate_root(path: Path) -> tuple[list[str], dict]:
    root = path.resolve()
    entries = {
        file.relative_to(root).as_posix()
        for file in root.rglob("*")
        if file.is_file()
    }
    version_path = root / "VERSION"
    product_version = version_path.read_text(encoding="utf-8").strip() if version_path.is_file() else ""
    missing = sorted(required_bundle_paths(product_version) - entries)
    errors = ["missing required bundle files: " + ", ".join(missing)] if missing else []
    bad = sorted(name for name in entries if forbidden(PurePosixPath(name)))
    if bad:
        errors.append("forbidden paths in installed bundle: " + ", ".join(bad[:20]))
    errors.extend(validate_documented_commands(root))
    return errors, {"entry_count": len(entries), "root": str(root), "product_version": product_version}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--wheel", type=Path)
    group.add_argument("--root", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0
    errors, details = validate_wheel(args.wheel) if args.wheel else validate_root(args.root)
    if args.manifest:
        if not args.wheel:
            errors.append("--manifest requires --wheel")
        else:
            errors.extend(validate_manifest(args.manifest, args.wheel, details.get("product_version", "")))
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
