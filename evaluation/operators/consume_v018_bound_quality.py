"""Reconsume actual approvals after exact-control predictions, without new labels."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root, expected):
    control = root / 'control'
    if (subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() != expected
            or subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])):
        raise ValueError('exact clean control required')
    archive = control / 'evaluation/evidence/0.18.0/clean-5d18efb-v1'
    source = archive / 'orchestration/consume_quality.py'
    inventory = json.loads((archive / 'inventory.json').read_bytes())
    row = next(r for r in inventory['files'] if r['path'] == str(source.relative_to(archive)))
    if sha(source) != row['sha256'] or source.stat().st_size != row['size_bytes']:
        raise ValueError('sealed quality orchestrator drift')
    code = source.read_text()
    replacements = [("EXPECTED = '5d18efb224fcf1652fc15809dafbe90a014e0886'", "EXPECTED = '" + expected + "'"),
        ("labels = source / 'structured-labels.json'", "labels = packet / 'review-submissions/2026-11-08-context-approved-v1/structured-labels.json'")]
    applied = []
    for old, new in replacements:
        if code.count(old) != 1:
            raise ValueError('ambiguous quality orchestration adaptation')
        code = code.replace(old, new)
        applied.append({'old': old, 'new': new, 'count': 1})
    target = root / 'consume_quality.py'
    with target.open('x') as handle:
        handle.write(code)
    env = {k: v for k, v in os.environ.items() if k not in ('RUN_ID', 'RUN_MANIFEST', 'RUN_DIR', 'CIRRODATA_WORKSPACE')}
    env.update(PYTHONPATH=str(control), CIRRODATA_SKILLS_ROOT=str(control), PYTHONDONTWRITEBYTECODE='1')
    with (root / 'quality-launcher.log').open('xb') as handle:
        result = subprocess.run([sys.executable, '-B', str(target)], cwd=control, env=env,
                                stdout=handle, stderr=subprocess.STDOUT)
    with (root / 'quality-adapter.json').open('x') as handle:
        handle.write(json.dumps({'control_commit': expected, 'source': str(source.relative_to(control)),
            'source_sha256': sha(source), 'adapter_sha256': sha(Path(__file__)),
            'generated_sha256': sha(target), 'literal_adapter': applied, 'returncode': result.returncode,
            'new_human_approvals_created': False, 'new_predictions_generated': False,
            'runtime_executed': False, 'held_out_claim': False}, indent=2) + '\n')
    if result.returncode:
        raise RuntimeError('quality consumption failed; raw log retained')
    print((root / 'quality-launcher.log').read_text(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--expected', required=True)
    args = parser.parse_args()
    run(args.root.resolve(), args.expected)
