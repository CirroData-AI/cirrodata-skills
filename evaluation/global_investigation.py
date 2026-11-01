"""Source-only input inventory; not a prediction, label or execution contract."""
from __future__ import annotations

import hashlib
import json
import re
import tarfile
from collections import Counter
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[1]
COHORTS = {'known_rule_non_regression', 'known_development_comparison', 'cross_family_diagnostic'}


def safe_file(root: Path, relative: str) -> Path:
    parts = PurePosixPath(relative)
    if not relative or parts.is_absolute() or '..' in parts.parts or '\\' in relative:
        raise ValueError('unsafe input inventory path')
    path = root / relative
    if any(p.is_symlink() for p in [path, *path.parents] if p != root.parent):
        raise ValueError('symlink input inventory path')
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('missing or escaping input inventory path')
    return path


def validate_inventory(directory: Path, source_root: Path = ROOT) -> dict:
    lock = json.loads(safe_file(directory, 'input-lock.json').read_bytes())
    if (lock.get('format') != 'source-only-evaluation-input-lock/v1'
            or lock.get('status') != 'initial_inputs_frozen_coverage_incomplete'
            or any(lock.get(key) is not False for key in (
                'held_out_claim', 'execution_authorized', 'labels_in_prediction_inputs'))):
        raise ValueError('input lock cannot claim acceptance or authority')
    if not re.fullmatch(r'[0-9a-f]{40}', lock.get('control_commit', '')):
        raise ValueError('exact control commit required')
    ids, paths, cohorts = set(), set(), Counter()
    for case in lock['cases']:
        cid, relative = case['case_id'], case['input']
        if cid in ids or relative in paths or relative != f'inputs/{cid}.yaml':
            raise ValueError('duplicate or noncanonical input identity')
        if (case['cohort'] not in COHORTS or case['classification'] != 'development'
                or not re.fullmatch(r'[0-9a-f]{40}', case['baseline_commit'])):
            raise ValueError('invalid cohort or baseline')
        raw = safe_file(directory, relative).read_bytes()
        if len(raw) != case['size_bytes'] or hashlib.sha256(raw).hexdigest() != case['sha256']:
            raise ValueError('frozen input hash/size drift')
        payload = yaml.safe_load(raw)
        if not isinstance(payload, dict) or set(payload) - {
            'schema_version', 'case_id', 'issue_ref', 'task_type', 'description', 'reproduction', 'source_policy'
        }:
            raise ValueError('input contains non-problem fields')
        if (payload.get('case_id') != cid
                or payload.get('source_policy') != {'historical_patch_available': False, 'labels_available': False}):
            raise ValueError('input identity or isolation policy mismatch')
        origin = safe_file(source_root, case['origin'])
        if 'archive_member' in case:
            if hashlib.sha256(origin.read_bytes()).hexdigest() != case['archive_sha256']:
                raise ValueError('source archive drift')
            member = case['archive_member']
            if not re.fullmatch(r'intake/community-[0-9]+-v1/input\.yaml', member):
                raise ValueError('only isolated intake members may be consumed')
            with tarfile.open(origin) as archive:
                matches = [m for m in archive.getmembers() if m.name == member]
                if len(matches) != 1 or not matches[0].isfile() or matches[0].size != len(raw):
                    raise ValueError('invalid source archive member')
                original = archive.extractfile(matches[0]).read()
        else:
            original = origin.read_bytes()
        if original != raw:
            raise ValueError('input differs from original frozen source')
        ids.add(cid)
        paths.add(relative)
        cohorts[case['cohort']] += 1
    actual = {p.relative_to(directory).as_posix() for p in (directory / 'inputs').rglob('*') if p.is_file() or p.is_symlink()}
    if not ids or actual != paths:
        raise ValueError('input allowlist is incomplete or empty')
    return {'status': 'input_integrity_verified', 'inputs': len(ids), 'cohorts': dict(sorted(cohorts.items())),
            'coverage': 'incomplete', 'baseline_replay': 'not_evaluated', 'label_accuracy': 'not_evaluated',
            'allowed_files': [], 'execution_authorized': False, 'held_out_claim': False}


if __name__ == '__main__':
    print(json.dumps(validate_inventory(ROOT / 'evaluation/global-investigation-v1'), indent=2))
