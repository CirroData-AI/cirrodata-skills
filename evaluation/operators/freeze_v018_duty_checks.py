"""Append final development check logs without rewriting earlier packets."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(log, gates, output):
    probe = ROOT / 'evaluation/evidence/0.18.0/duty-chains-development-v1/latest'
    summary = json.loads((probe / 'summary.json').read_bytes())
    for path, digest in summary['product_source_sha256'].items():
        assert sha(ROOT / path) == digest
    text = log.read_text()
    match = re.search(r'^Ran (\d+) tests in ([\d.]+)s$', text, re.M)
    assert match and int(match[1]) == 789 and re.search(r'^OK$', text, re.M)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(log, output / 'full-tests.log')
    shutil.copyfile(gates, output / 'gates.log')
    shutil.copyfile(Path(__file__), output / 'producer.py')
    (output / 'summary.json').write_text(json.dumps({
        'status': 'dirty_control_development_checks_not_acceptance',
        'tests': int(match[1]), 'seconds': float(match[2]),
        'probe_summary_sha256': sha(probe / 'summary.json'),
        'product_source_sha256': summary['product_source_sha256'],
        'formal_clean_replay_for_new_code': False,
        'quality_metrics_calculated': False, 'release_ready': False,
        'automatic_mutation_authorized': False}, indent=2) + '\n')
    (output / 'inventory.json').write_text(json.dumps({'files': [{
        'path': p.name, 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.iterdir()) if p.is_file()]}, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log', type=Path, required=True)
    parser.add_argument('--gates', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    freeze(args.log, args.gates, args.output)
