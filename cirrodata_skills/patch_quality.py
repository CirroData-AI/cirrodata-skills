"""Verify the localization implementation inherited by the 0.18.1 patch."""
from pathlib import Path

import yaml

from .release_binding import git

BASE = 'a49e6bc602359d51a299bf240f28448b71a812b3'
PROFILE = '0.18.1-stability/v1'
# Reviewed CLI and Make changes outside retrieval. Bind the complete files so that
# argument defaults and dispatch cannot change independently of the investigation.
ENTRY_BLOBS = {
    'cirrodata_skills/cli.py': '156af14e0e0c11f1b3dbeaa3865d584a47eb02b3',
    'Makefile': 'b41b942d9f71e84116b76e80b51bbf2daebee466',
}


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
                'historical_reference': {'commit': BASE, 'attempts': 20, 'scorable': 12,
                                         'original_first_pass': '8/9', 'missing_pair': '#66024'}}
    except (AttributeError, OSError, ValueError, yaml.YAMLError) as exc:
        return {'status': 'blocked', 'errors': [str(exc)]}
