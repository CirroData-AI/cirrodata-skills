"""Exact repository/index provenance. Legacy indexes are debug-only, never bound inputs."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

SCHEMA = "cirrodata.repository-index-binding/v1"
RELATION_SCHEMA = "cirrodata.repository-index-binding/v2"
INDEX_FILES = ("files.jsonl", "symbols.jsonl", "tests.jsonl")


class IndexBindingError(ValueError):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def repository_identity(repo: Path) -> dict:
    def git(*args):
        result = subprocess.run(['git', '--no-replace-objects', '-C', str(repo), *args],
                                text=True, capture_output=True, timeout=30)
        if result.returncode:
            raise IndexBindingError('INDEX_REPOSITORY_UNBOUND: expected a clean Git checkout; rebuild the index')
        return result.stdout.strip()
    try:
        if Path(git('rev-parse', '--show-toplevel')).resolve() != repo.resolve():
            raise IndexBindingError('INDEX_REPOSITORY_UNBOUND: index must target the Git worktree root')
        if git('status', '--porcelain=v1', '--untracked-files=normal'):
            raise IndexBindingError('INDEX_REPOSITORY_DIRTY: rebuild from the clean bound checkout')
        return {'repo_dir': str(repo.resolve()), 'head_sha': git('rev-parse', 'HEAD'),
                'tree_sha': git('rev-parse', 'HEAD^{tree}')}
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise IndexBindingError('INDEX_REPOSITORY_UNBOUND: Git identity unavailable') from exc


def bind_index(repo: Path, index: Path, before: dict | None, *, config: dict, producer: str) -> dict:
    if before is None:
        return {'schema_version': SCHEMA, 'status': 'unbound', 'reason': 'debug_only_nonclean_or_non_git_source'}
    after = repository_identity(repo)
    if before != after:
        raise IndexBindingError('INDEX_SOURCE_CHANGED: repository changed during indexing; discard and rebuild')
    names = INDEX_FILES + ('relations.jsonl',) if config.get('relation_index_version') == 1 else INDEX_FILES
    return {'schema_version': RELATION_SCHEMA if len(names) > 3 else SCHEMA, 'status': 'bound', **after,
            'producer_version': producer, 'extraction_config': config,
            'index_files_sha256': {name: sha256(index / name) for name in names}}


def validate_index(repo: Path, index: Path, baseline: str | None = None) -> dict:
    """Fail closed for public workflow consumers; do not migrate legacy bytes in place."""
    try:
        summary_path = index / 'summary.json'
        if summary_path.is_symlink() or not summary_path.is_file():
            raise IndexBindingError('INDEX_BINDING_MISSING: rebuild the bound repository index')
        summary = json.loads(summary_path.read_text())
        binding = summary.get('repository_binding', {})
        if binding.get('schema_version') not in (SCHEMA, RELATION_SCHEMA) or binding.get('status') != 'bound':
            raise IndexBindingError('INDEX_BINDING_MISSING: legacy/debug index cannot enter a bound run; rebuild')
        identity = repository_identity(repo)
        if any(binding.get(key) != value for key, value in identity.items()) or (baseline and identity['head_sha'] != baseline):
            raise IndexBindingError('INDEX_BASELINE_MISMATCH: index is for another checkout/commit; rebuild')
        if summary.get('repo_dir') != identity['repo_dir']:
            raise IndexBindingError('INDEX_BASELINE_MISMATCH: index summary repository differs')
        if not binding.get('producer_version') or not isinstance(binding.get('extraction_config'), dict):
            raise IndexBindingError('INDEX_CONFIG_UNBOUND: rebuild the index with extraction provenance')
        hashes = binding.get('index_files_sha256', {})
        names = INDEX_FILES + ('relations.jsonl',) if binding['schema_version'] == RELATION_SCHEMA else INDEX_FILES
        if set(hashes) != set(names):
            raise IndexBindingError('INDEX_CONTENT_UNBOUND: rebuild all bound index records')
        if binding['schema_version'] == RELATION_SCHEMA and binding['extraction_config'].get('relation_index_version') != 1:
            raise IndexBindingError('INDEX_CONFIG_UNBOUND: relation extractor version missing')
        for name in names:
            path = index / name
            if path.is_symlink() or not path.is_file() or sha256(path) != hashes[name]:
                raise IndexBindingError('INDEX_CONTENT_MISMATCH: ' + name + '; rebuild')
        if not (index / 'files.jsonl').stat().st_size:
            raise IndexBindingError('INDEX_CONTENT_EMPTY: no indexed repository files; check source and rebuild')
        return binding
    except (OSError, json.JSONDecodeError, AttributeError, TypeError) as exc:
        raise IndexBindingError('INDEX_BINDING_INVALID: rebuild the bound repository index') from exc
