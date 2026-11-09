"""Bind human release approval to a candidate, allowing only finalization material."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import yaml

SCHEMA = 'cirrodata.release-candidate-binding/v1'


def binding_digest(binding: dict) -> str:
    return hashlib.sha256(json.dumps(binding, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def finalization_paths(version: str, relative_plan: str) -> set[str]:
    allowed = {'README.md', 'CLAUDE.md', 'CHANGELOG.md', 'VERSIONS.md',
               'docs/compatibility-matrix.md', 'docs/release-checklist.md', 'docs/release-operator-runbook.md',
               'docs/current-operator-docs.json', 'release/team-trial-plan.yaml', relative_plan}
    allowed.update(f'docs/v{version}-{name}.md' for name in (
        'scope-freeze', 'release-notes', 'release-acceptance', 'development-validation', 'plan-audit'))
    return allowed


def bundled_worktree_errors(root: Path, plan_path: Path) -> list[str]:
    """Git ignores do not exclude files from setup.py's recursive bundle walk."""
    version = git(root, 'show', 'HEAD:VERSION').decode().strip()
    allowed = finalization_paths(version, plan_path.resolve().relative_to(root.resolve()).as_posix())
    tracked = {}
    for raw in git(root, 'ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
        if raw:
            metadata, name = raw.split(b'\t', 1)
            tracked[name.decode()] = metadata.decode().split()[2]
    for name in ('VERSION', 'Makefile', 'setup.py', 'pyproject.toml', 'MANIFEST.in'):
        path = root / name
        if name in tracked:
            raw = path.read_bytes()
            actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            if path.is_symlink() or tracked[name] != actual:
                return ['release bundle product/build entry content differs from the approved Git source: ' + name]
    for directory in ('cirrodata_skills', 'docs', 'examples', 'knowledge-map', 'release', 'schemas', 'scripts', 'skills', 'workflows'):
        for path in (root / directory).rglob('*'):
            relative = path.relative_to(root)
            if (any(part.startswith('.') or part == '__pycache__' for part in relative.parts)
                    or path.suffix in {'.pyc', '.pyo'} or not path.is_file()):
                continue
            if path.is_symlink():
                return ['release bundle contains a symlink; use regular candidate-bound source files']
            name = relative.as_posix()
            if name in allowed or name.startswith(f'release/evidence/{version}/'):
                continue
            raw = path.read_bytes()
            actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            if tracked.get(name) != actual:
                return ['release bundle contains untracked/ignored or modified product content: ' + name]
    return []


def git(root: Path, *args: str) -> bytes:
    result = subprocess.run(['git', '--no-replace-objects', '-C', str(root), *args], capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError('release candidate Git binding is unavailable')
    return result.stdout


def fingerprint(root: Path, commit: str, plan_path: Path) -> str:
    """Everything is protected unless explicitly declared release finalization content."""
    relative_plan = plan_path.resolve().relative_to(root.resolve()).as_posix()
    version = git(root, 'show', f'{commit}:VERSION').decode().strip()
    allowed = finalization_paths(version, relative_plan)
    entries = []
    for raw in git(root, 'ls-tree', '-rz', '--full-tree', commit).split(b'\0'):
        if not raw:
            continue
        metadata, name = raw.split(b'\t', 1)
        path = name.decode('utf-8')
        if path in allowed or path.startswith(f'release/evidence/{version}/'):
            continue
        entries.append([path, metadata.decode()])
    try:
        plan = yaml.safe_load(git(root, 'show', f'{commit}:{relative_plan}'))
    except yaml.YAMLError as exc:
        raise ValueError('release candidate trial plan is invalid YAML') from exc
    if not isinstance(plan, dict):
        raise ValueError('release candidate trial plan must be a mapping')
    # Scenario/policy/evidence declarations cannot change after approval.
    projection = {key: value for key, value in plan.items() if key not in {'approvals', 'candidate_binding'}}
    value = {'entries': sorted(entries), 'trial_plan': projection}
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), default=str).encode()).hexdigest()


def candidate_binding(root: Path, plan_path: Path) -> dict:
    commit = git(root, 'rev-parse', 'HEAD').decode().strip()
    return {'schema_version': SCHEMA, 'candidate_commit': commit,
            'product_fingerprint': fingerprint(root, commit, plan_path)}


def validate_binding(root: Path, plan_path: Path) -> list[str]:
    try:
        plan = yaml.safe_load(plan_path.read_text())
        binding = plan.get('candidate_binding', {})
        if (not isinstance(binding, dict) or binding.get('schema_version') != SCHEMA
                or not re.fullmatch('[a-f0-9]{40}', str(binding.get('candidate_commit', '')))
                or not re.fullmatch('[a-f0-9]{64}', str(binding.get('product_fingerprint', '')))):
            return ['release approvals are not candidate-bound; freeze a clean candidate and obtain new human approvals']
        commit = binding['candidate_commit']
        approvals = {item.get('role'): item for item in plan.get('approvals', []) if isinstance(item, dict)}
        for role in ('release_owner', 'pilot_operator'):
            if approvals.get(role, {}).get('candidate_binding_sha256') != binding_digest(binding):
                return [f'approval {role} is not bound to this candidate; obtain new human approval']
        git(root, 'merge-base', '--is-ancestor', commit, 'HEAD')
        approved = fingerprint(root, commit, plan_path)
        current = fingerprint(root, 'HEAD', plan_path)
        if approved != binding['product_fingerprint'] or current != approved:
            return ['approved release candidate product/scenario content changed; obtain new human approvals']
        return bundled_worktree_errors(root, plan_path)
    except (OSError, ValueError, KeyError, AttributeError, yaml.YAMLError, subprocess.TimeoutExpired) as exc:
        return ['cannot verify release approval candidate binding: ' + str(exc)]
