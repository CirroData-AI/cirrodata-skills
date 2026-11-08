"""Archive clean evaluator consumption; never relabel an old prediction as new."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from evaluation.operators.archive_v018_business_development import verify_inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(work, output):
    control = work / 'control'
    result = json.loads((work / 'consumer-review/acceptance.json').read_bytes())
    commit = subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip()
    if (result['consumer_commit'] != commit or
            subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all']) or
            not result['consumer_worktree_clean_before_and_after'] or
            result['old_predictions_regenerated_or_overwritten'] or result['release_ready']):
        raise ValueError('exact clean read-only consumer proof required')
    match = re.search(rb'Ran (\d+) tests in ([\d.]+)s\s+OK', (work / 'tests.log').read_bytes())
    if not match:
        raise ValueError('complete passing clean test log required')
    output.mkdir(parents=True, exist_ok=False)
    for path in (work / 'consumer-review').iterdir():
        if path.is_file():
            shutil.copyfile(path, output / path.name)
    for name in ('tests.log', 'run.py', 'run-v2.py', 'consumer.log', 'consumer-v2.log'):
        shutil.copyfile(work / name, output / name)
    shutil.copyfile(Path(__file__), output / 'archive-operator.py')
    origin = control / 'evaluation/evidence/0.18.0/clean-98c83ab-v1'
    binding = {'consumer_commit': commit, 'consumer_clean': True,
        'tests_passed': int(match[1]), 'test_seconds': float(match[2]),
        'original_prediction_archive': str(origin.relative_to(control)),
        'original_prediction_inventory_sha256': sha(origin / 'inventory.json'),
        'portable_bindings_sha256': sha(origin / 'quality/portable-bindings.json'),
        'prediction_controls': {'baseline': '0d6317bfff5cca18b2976a8a799b19dca196087a',
                                'candidate': '98c83ab'},
        'first_orchestration_failure_preserved': 'run.py used an already-materialized output directory; retry changed output path only',
        'scope': 'clean_consumer_replay_not_new_investigation_or_runtime',
        'quality_status': 'blocked', 'release_ready': False}
    (output / 'binding.json').write_text(json.dumps(binding, indent=2) + '\n')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    (output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'), **binding}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(archive(args.work.resolve(), args.output.resolve())))
