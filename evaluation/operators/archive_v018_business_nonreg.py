"""Persist a fixed dirty-control repository replay, not clean acceptance."""
import argparse
import json
from pathlib import Path
import shutil

from evaluation.operators.archive_v018_business_development import read, sha, verify_inventory, write


def archive(workspace, prefix, output):
    replay, evaluation, comparison = (read(Path(str(prefix) + '-' + name + '.json'))
        for name in ('replay', 'evaluation', 'comparison'))
    assert replay['status'] == 'development_passed_uncommitted' and replay['worktree_unchanged']
    assert not replay['control_plane']['worktree_clean'] and len(replay['cases']) == 9
    assert comparison['status'] == 'passed' and evaluation['metrics']['cases'] == 9
    assert comparison['current_report_sha256'] == sha(Path(str(prefix) + '-evaluation.json'))
    output.mkdir(parents=True, exist_ok=False)
    for directory in ('runs', 'predictions'):
        shutil.copytree(workspace / directory, output / directory)
    for name in ('replay', 'evaluation', 'comparison'):
        shutil.copyfile(Path(str(prefix) + '-' + name + '.json'), output / (name + '.json'))
    shutil.copyfile(Path(str(prefix) + '.log'), output / 'replay.log')
    shutil.copyfile(workspace / 'repo-index/summary.json', output / 'index-summary.json')
    root = Path(__file__).resolve().parents[2]
    baseline = root / 'evaluation/evidence/0.18.0/clean-3e39b40-v1/non-regression/nine-case-evaluation.json'
    assert comparison['baseline_report_sha256'] == sha(baseline)
    shutil.copyfile(baseline, output / 'comparison-baseline.json')
    shutil.copyfile(Path(__file__), output / Path(__file__).name)
    write(output / 'limitations.json', {'status': 'development_repository_non_regression_passed',
        'control_head_is_not_a_clean_binding': True,
        'control_state_sha256': replay['control_plane']['state_sha256'],
        'source_worktree_unchanged': True, 'cases': 9,
        'compile_or_database_regression_executed': False, 'new_investigation_quality_claim': False,
        'prior_cloud_blocker_accuracy_limitation_preserved': True, 'release_ready': False})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--prefix', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(archive(args.workspace, args.prefix, args.output)))
