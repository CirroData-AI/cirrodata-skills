"""Keep local evaluator checks durable without calling them clean acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.operators.archive_v018_business_development import verify_inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(root, check, tests_log, output):
    raw = tests_log.read_bytes()
    match = re.search(rb'Ran (\d+) tests in ([\d.]+)s\s+OK', raw)
    if not match:
        raise ValueError('completed passing local test log required')
    quality = json.loads((check / 'quality.json').read_bytes())
    scope = json.loads((check / 'scope.json').read_bytes())
    if quality['status'] != 'blocked' or quality['quality_metrics_calculated'] or scope['new_approvals']:
        raise ValueError('development result must not claim missing labels or quality acceptance')
    output.mkdir(parents=True, exist_ok=False)
    for path in check.iterdir():
        if path.is_file():
            shutil.copyfile(path, output / path.name)
    shutil.copyfile(tests_log, output / 'tests.log')
    sources = output / 'implementation'
    sources.mkdir()
    for name in ('review_batches.py', 'review_consumption.py', 'investigation_quality.py', 'investigation_arms.py'):
        shutil.copyfile(root / 'evaluation' / name, sources / name)
    shutil.copyfile(Path(__file__), output / 'operator.py')
    batch = root / ('evaluation/global-investigation-labels-v4/review-submissions/' +
        ('2026-11-08-filled-delta-approved-v1' if scope.get('existing_explicit_confirmations_consumed')
         else '2026-11-08-incremental-review-v2'))
    metadata = {'status': 'local_development_not_clean_commit_acceptance',
        'local_tests_passed': int(match[1]), 'local_test_seconds': float(match[2]),
        'review_batch_inventory_sha256': sha(batch / 'inventory.json'),
        'review_batch_sha256': json.loads((batch / 'batch.json').read_bytes())['batch_sha256'],
        'new_human_approvals': 0, 'quality_metrics_calculated': False,
        'release_ready': False, 'source_or_predictions_regenerated': False}
    with (output / 'binding.json').open('x') as handle:
        handle.write(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n')
    with (output / 'inventory.json').open('x') as handle:
        handle.write(json.dumps({'files': [{'path': str(p.relative_to(output)),
            'size_bytes': p.stat().st_size, 'sha256': sha(p)}
            for p in sorted(output.rglob('*')) if p.is_file() and p.name != 'inventory.json']}, indent=2) + '\n')
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'), **metadata}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root', 'check', 'tests-log', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(archive(args.root.resolve(), args.check.resolve(), args.tests_log.resolve(), args.output.resolve())))
