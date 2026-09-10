#!/usr/bin/env python3
"""Validate the published CirroData Skill product shape."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover - exercised by operator environments
    raise SystemExit("PyYAML is required. Install the project dependencies first.") from exc


VERSION = "2026-09-10-v3.1-progressive-disclosure-contract"
PRODUCT_SCHEMA = "cirrodata.skill-product/v1"
NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DIRECT_SCRIPT_PATTERN = re.compile(r"(?:python(?:3)?|/python\S*)\s+[^\n`]*scripts/[a-zA-Z0-9_]+\.py")
SCRIPT_VERSION_PATTERN = re.compile(r'^VERSION\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)


def read_yaml(path: Path) -> dict:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"missing file: {path}") from None
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML object: {path}")
    return value


def read_frontmatter(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValueError(f"missing file: {path}") from None
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise ValueError(f"missing YAML frontmatter: {path}")
    try:
        value = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid frontmatter in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"frontmatter must be an object: {path}")
    return value


def validate_skill(root: Path, name: str, compatibility: bool) -> list[str]:
    errors: list[str] = []
    skill_dir = root / "skills" / name
    skill_md = skill_dir / "SKILL.md"
    agent_yaml = skill_dir / "agents" / "openai.yaml"

    if not NAME_PATTERN.fullmatch(name):
        errors.append(f"invalid skill name: {name}")
        return errors

    try:
        frontmatter = read_frontmatter(skill_md)
    except ValueError as exc:
        errors.append(str(exc))
        return errors

    if frontmatter.get("name") != name:
        errors.append(f"frontmatter name mismatch for {name}")
    description = frontmatter.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append(f"missing description for {name}")
    elif len(description) > 200:
        errors.append(f"description for {name} exceeds 200 characters")
    if not set(frontmatter).issubset({"name", "description", "metadata"}):
        errors.append(f"frontmatter for {name} contains unsupported keys")

    text = skill_md.read_text(encoding="utf-8")
    if len(text.splitlines()) > 40:
        errors.append(f"{name} SKILL.md exceeds 40 lines")
    references = skill_dir / "references"
    reference_files = list(references.glob("*.md")) if references.is_dir() else []
    if not reference_files or "references/" not in text:
        errors.append(f"{name} must route conditional detail to references")
    if "CIRRODATA_SKILLS_ROOT" not in text or 'make -C "$CIRRODATA_SKILLS_ROOT"' not in text:
        errors.append(f"{name} does not define cwd-independent root execution")
    if "cirrodata-skills root" not in text:
        errors.append(f"{name} does not define the installed-bundle root fallback")
    if DIRECT_SCRIPT_PATTERN.search(text):
        errors.append(f"{name} directly invokes a control-plane script instead of the CLI")
    if compatibility and any(value in text for value in (".skill-runs/", "CIRRODATA_SKILLS_ROOT/.generated")):
        errors.append(f"compatibility skill {name} writes runtime state under the control-plane root")
    if compatibility:
        for required in ("cirrodata-skills bootstrap-check", "cirrodata-skills make --workspace"):
            if required not in text:
                errors.append(f"compatibility skill {name} must use {required}")

    metadata = frontmatter.get("metadata") if isinstance(frontmatter.get("metadata"), dict) else {}
    versions = metadata.get("script_versions", {})
    if versions:
        if not isinstance(versions, dict):
            errors.append(f"script_versions for {name} must be a mapping")
        else:
            for script_name, declared_version in versions.items():
                script_path = root / "scripts" / str(script_name)
                if not script_path.is_file():
                    errors.append(f"script_versions for {name} names missing script: {script_name}")
                    continue
                match = SCRIPT_VERSION_PATTERN.search(script_path.read_text(encoding="utf-8"))
                actual_version = match.group(1) if match else ""
                if declared_version != actual_version:
                    errors.append(f"script version mismatch for {name}: {script_name} declares {declared_version}, actual={actual_version or '(missing)'}")

    try:
        agent = read_yaml(agent_yaml)
    except ValueError as exc:
        errors.append(str(exc))
        return errors
    interface = agent.get("interface")
    if not isinstance(interface, dict):
        errors.append(f"missing interface metadata for {name}")
        return errors
    short = interface.get("short_description")
    if not isinstance(short, str) or not 25 <= len(short) <= 64:
        errors.append(f"short_description for {name} must be 25-64 characters")
    prompt = interface.get("default_prompt")
    if not isinstance(prompt, str) or f"${name}" not in prompt:
        errors.append(f"default_prompt for {name} must mention ${name}")

    implicit = (agent.get("policy") or {}).get("allow_implicit_invocation", True)
    if compatibility and implicit is not False:
        errors.append(f"compatibility skill {name} must disable implicit invocation")
    if not compatibility and implicit is False:
        errors.append(f"public skill {name} must allow implicit invocation")
    return errors


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    try:
        product = read_yaml(root / "skills" / "skill-product.yaml")
    except ValueError as exc:
        return [str(exc)]
    if product.get("schema_version") != PRODUCT_SCHEMA:
        errors.append(f"schema_version must be {PRODUCT_SCHEMA}")

    public = product.get("public_entries")
    compatibility = product.get("compatibility_entries")
    if not isinstance(public, list) or not all(isinstance(item, str) for item in public):
        errors.append("public_entries must be a list of skill names")
        public = []
    if not isinstance(compatibility, list) or not all(isinstance(item, str) for item in compatibility):
        errors.append("compatibility_entries must be a list of skill names")
        compatibility = []
    if set(public) & set(compatibility):
        errors.append("public_entries and compatibility_entries must not overlap")
    if product.get("default_entry") not in public:
        errors.append("default_entry must be a public entry")

    declared = set(public) | set(compatibility)
    actual = {
        path.parent.name
        for path in (root / "skills").glob("*/SKILL.md")
        if path.is_file()
    }
    if declared != actual:
        errors.append(
            "skill product inventory mismatch: "
            f"declared={sorted(declared)}, actual={sorted(actual)}"
        )

    for marker in product.get("root_markers") or []:
        if not isinstance(marker, str) or not (root / marker).exists():
            errors.append(f"missing root marker: {marker}")
    for name in public:
        errors.extend(validate_skill(root, name, compatibility=False))
    for name in compatibility:
        errors.extend(validate_skill(root, name, compatibility=True))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0
    root = Path(args.root).resolve()
    errors = validate(root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    product = read_yaml(root / "skills" / "skill-product.yaml")
    total = len(product["public_entries"]) + len(product["compatibility_entries"])
    print(
        f"Skill product valid: {total} skills, "
        f"default={product['default_entry']}, "
        f"public={len(product['public_entries'])}, "
        f"compatibility={len(product['compatibility_entries'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
