"""Compare scoring protocols over unchanged raw arms; never rerun localization."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from evaluation.investigation_quality import evaluate


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(source, materials, output, repositories):
    control = materials / 'control'
    packet = control / 'evaluation/global-investigation-labels-v4'
    summary = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
    approved = packet / 'review-submissions/2026-11-08-filled-delta-approved-v1'
    original = materials / 'consumer-review'
    protocol = materials / 'scoring-protocol-v2.json'
    if protocol.exists():
        if sha(protocol) != sha(source / 'evaluation/global-investigation-v1/scoring-protocol-v2.json'):
            raise ValueError('refuse overwriting another protocol')
    else:
        shutil.copyfile(source / 'evaluation/global-investigation-v1/scoring-protocol-v2.json', protocol)
    def ref(path, base=materials):
        return {'path': str(path.relative_to(base)), 'sha256': sha(path)}
    bindings = {name: sha(original / name) for name in ('baseline.json', 'candidate.json')}
    output.mkdir(parents=True, exist_ok=False)
    results = {}
    for version in ('v1', 'v2'):
        results[version] = evaluate(materials, packet, summary, sha(summary),
            ref(original / 'baseline.json'), ref(original / 'candidate.json'),
            ref(control / 'evaluation/global-investigation-v1/thresholds-v1.json'),
            ref(control / 'evaluation/global-investigation-v1/input-lock.json'),
            repositories=repositories, review_batch_ref=ref(approved / 'batch.json', packet),
            review_receipt_ref=ref(approved / 'receipt.json', packet),
            scoring_protocol_ref=ref(protocol) if version == 'v2' else None)
        (output / (version + '.json')).write_text(json.dumps(results[version], ensure_ascii=False, indent=2) + '\n')
    assert bindings == {name: sha(original / name) for name in bindings}
    assert all(r['attempt_denominator'] == 17 and not r['release_ready'] for r in results.values())
    implementation = output / 'implementation'
    implementation.mkdir()
    for name in ('investigation_quality.py', 'investigation_arms.py', 'investigation_scoring.py'):
        shutil.copyfile(source / 'evaluation' / name, implementation / name)
    shutil.copyfile(Path(__file__), output / 'operator.py')
    shutil.copyfile(protocol, output / protocol.name)
    comparison = {'status': 'development_scoring_comparison_not_clean_acceptance',
        'source_head': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD']).decode().strip(),
        'source_dirty': bool(subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'])),
        'unchanged_prediction_manifests': bindings,
        'scorable_autonomous_cases': {v: r['scored_autonomous_cases'] for v, r in results.items()},
        'quality_status': {v: r['status'] for v, r in results.items()},
        'thresholds_changed': False, 'source_top_k': 5, 'necessary_companions_removed': False,
        'predictions_regenerated': False, 'new_human_approvals': 0, 'runtime_executed': False,
        'release_ready': False}
    (output / 'comparison.json').write_text(json.dumps(comparison, indent=2) + '\n')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    (output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
    return {'inventory_sha256': sha(output / 'inventory.json'), **comparison}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'materials', 'output'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--repo', action='append', default=[])
    args = parser.parse_args()
    repos = dict(value.split('=', 1) for value in args.repo)
    print(json.dumps(run(args.source.resolve(), args.materials.resolve(), args.output.resolve(),
                         {k: Path(v) for k, v in repos.items()})))
