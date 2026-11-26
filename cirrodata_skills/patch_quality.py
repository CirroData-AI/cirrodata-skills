"""Verify the localization implementation inherited by the 0.18.1 patch."""
import hashlib
import json
from pathlib import Path

import yaml

from .release_binding import git

BASE = 'a49e6bc602359d51a299bf240f28448b71a812b3'
PROFILE = '0.18.1-stability/v1'
# Reviewed CLI and Make changes outside retrieval. Bind the complete files so that
# argument defaults and dispatch cannot change independently of the investigation.
ENTRY_BLOBS = {
    'cirrodata_skills/cli.py': '7e229296423193986d6b34c5d828236e0bc54669',
    'skills/doris-repair-cycle/SKILL.md': '3d941c6af32948875be415de03fc3ddc6e05531b',
    'Makefile': 'b41b942d9f71e84116b76e80b51bbf2daebee466',
}


HISTORY = {
    'score': '85409a0ec76c9898c78d2d39d0951ff647bdce3f8c3264ed72587ff45c16ebeb',
    'decision': '6bebc4b6ec08de38ec66f8ef70f37f80dbfd42f060aacf451764485c0eef9414',
}


def historical_reference(plan, directory):
    objects = {}
    for key, expected in HISTORY.items():
        path = directory / plan['historical_reference'][key]
        if path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError('oversized historical ' + key)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('historical ' + key + ' digest mismatch')
        objects[key] = json.loads(raw)
    score, decision = objects['score'], objects['decision']
    original = score['original_metrics']['candidate']
    # Named in the archived formal acceptance; report hit flags come from the pinned score.
    families = {'community-68714-v1', 'community-68749-v1', 'historical-storage-68715-v1'}
    hits = [row['case_id'] for row in score['cases'] if row['case_id'] in families
            and row['candidate']['complete_responsibility_hit']]
    return {'rule_uncovered_first_pass_cases': hits, 'commit': BASE, 'sha256': HISTORY, 'status': score['status'],
            'attempts': score['attempt_denominator'], 'scorable': score['scored_autonomous_cases'],
            'domain_counts': score['domain_counts'], 'limited_sample_domains': score['limited_sample_domains'],
            'first_pass_hits': original['responsibility_hits'], 'first_pass_denominator': original['case_denominator'],
            'reviewed_useful_uncovered_families_passed': score['checks']['reviewed_useful_uncovered_families'],
            'unscored_supported_cases': score['unscored_supported_cases'],
            'historical_exception_scope': decision['release_scope']}


def verify(root: Path, plan_path: Path):
    try:
        plan = yaml.safe_load(plan_path.read_bytes())
        if plan.get('patch_quality_policy') != PROFILE or any(key in plan for key in (
                'investigation_quality', 'release_quality_exception', 'release_quality_exception_decision')):
            raise ValueError('0.18.1 requires its own stability policy')
        head = git(root, 'rev-parse', 'HEAD').decode().strip()
        git(root, 'merge-base', '--is-ancestor', BASE, head)
        paths = ['cirrodata_skills', 'knowledge-map', 'schemas', 'skills', 'scripts', 'workflows',
                 'setup.py', 'pyproject.toml', 'MANIFEST.in', 'Makefile']
        changed = set(git(root, 'diff', '--name-only', '-z', BASE, head, '--', *paths).decode().split('\0')) - {''}
        release_only = {'cirrodata_skills/patch_quality.py', 'cirrodata_skills/skill_install.py',
                        'cirrodata_skills/release_investigation_quality.py',
                        'scripts/release_readiness.py', 'scripts/validate_team_trial.py'}
        unexpected = changed - release_only - ENTRY_BLOBS.keys()
        if unexpected:
            raise ValueError('localization equivalence requires review: ' + ', '.join(sorted(unexpected)))
        for path, expected in ENTRY_BLOBS.items():
            if git(root, 'rev-parse', f'{head}:{path}').decode().strip() != expected:
                raise ValueError('reviewed dispatch changed: ' + path)
        return {'status': 'equivalent_patch', 'errors': [], 'profile': PROFILE, 'candidate_commit': head,
                'historical_reference': historical_reference(plan, plan_path.parent)}
    except (AttributeError, KeyError, TypeError, OSError, ValueError, yaml.YAMLError) as exc:
        return {'status': 'blocked', 'errors': [str(exc)]}
