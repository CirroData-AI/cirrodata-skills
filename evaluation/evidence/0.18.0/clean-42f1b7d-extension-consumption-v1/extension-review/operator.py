"""Consume historical extension assets without rerunning or pooling predictions."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from evaluation.investigation_quality import evaluate
from evaluation.review_consumption import consume_reviews


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(source, materials, output, repositories):
    control = materials / 'control'
    original = materials / 'consumer-review'
    packet = source / 'evaluation/global-investigation-labels-v4'
    registry = packet / 'extension-inventory-v1.json'
    summary = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
    approved = packet / 'review-submissions/2026-11-08-filled-delta-approved-v1'
    def ref(path, base=materials):
        return {'path': str(path.relative_to(base)), 'sha256': sha(path)}
    output.mkdir(parents=True, exist_ok=False)
    manifest_hashes = {name: sha(original / name) for name in ('baseline.json', 'candidate.json')}
    # Derived manifests refer to unchanged, already-inventoried files. They do
    # not pretend a new original summary existed for the extension workers.
    for name, archive, directory in (
            ('baseline', 'historical-extension-baselines-v1', 'original-control-arms'),
            ('candidate', 'clean-98c83ab-extensions-v1', 'committed-arms')):
        manifest = json.loads((original / (name + '.json')).read_bytes())
        original_cases = dict(manifest['cases'])
        manifest['format'] = 'investigation-evaluation-arm/v2'
        archive_root = control / 'evaluation/evidence/0.18.0' / archive
        for row in json.loads(registry.read_bytes())['cases']:
            cid = row['case_id']
            work = archive_root / directory
            result_path = work / 'reports' / (cid + '.result.json')
            result = json.loads(result_path.read_bytes())
            manifest['cases'][cid] = {'control_commit': result['control_commit'],
                'input': ref(work / 'workspace/inputs' / cid / 'input.json'),
                'contract': ref(work / 'workspace/runs' / cid / 'repair-cycle-input.json'),
                'report': ref(work / 'reports' / (cid + '.json')), 'result': ref(result_path),
                'outcome': result['outcome'], 'provenance': {
                    'kind': 'historical_extension_result', 'inventory': ref(archive_root / 'inventory.json')}}
        assert {cid: manifest['cases'][cid] for cid in original_cases} == original_cases
        (output / (name + '.json')).write_text(json.dumps(manifest, indent=2) + '\n')
    kwargs = {'repositories': repositories, 'review_batch_ref': ref(approved / 'batch.json', packet),
              'review_receipt_ref': ref(approved / 'receipt.json', packet),
              'extension_inventory_ref': ref(registry, packet)}
    consumed = consume_reviews(packet, summary, sha(summary), **kwargs)
    quality = evaluate(materials, packet, summary, sha(summary),
        ref(output / 'baseline.json'), ref(output / 'candidate.json'),
        ref(control / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        ref(control / 'evaluation/global-investigation-v1/input-lock.json'),
        scoring_protocol_ref=ref(control / 'evaluation/global-investigation-v1/scoring-protocol-v2.json'), **kwargs)
    assert quality['attempt_denominator'] == 20
    assert consumed['extension_inventory']['original_case_denominator'] == 17
    assert quality['structured_labels_verified'] == 12 and quality['independent_responses'] == 19
    assert quality['scored_autonomous_cases'] == 5 and quality['status'] == 'blocked'
    assert not quality['quality_metrics_calculated'] and quality['original_metrics'] is None
    assert quality['extension_metrics'] is None and not quality['release_ready']
    assert manifest_hashes == {name: sha(original / name) for name in manifest_hashes}
    for name, data in [('consumption.json', consumed), ('quality.json', quality)]:
        (output / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    dirty = bool(subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=all']))
    binding = {'status': 'development_extension_consumption_not_release_acceptance',
        'consumer_head': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD']).decode().strip(),
        'consumer_dirty': dirty, 'unchanged_original_prediction_manifests': manifest_hashes,
        'original_attempts': 17, 'historical_extension_attempts': 3,
        'source_labels_reused': 12, 'independent_case_responses_consumed': 19,
        'scorable_cases': 5, 'new_human_approvals': 0,
        'quality_status': 'blocked', 'original_and_extension_metrics_pooled': False,
        'predictions_regenerated': False, 'runtime_executed': False, 'release_ready': False,
        'extension_registry_sha256': sha(registry)}
    (output / 'binding.json').write_text(json.dumps(binding, indent=2) + '\n')
    (output / 'implementation').mkdir()
    for name in ('review_consumption.py', 'review_batches.py', 'investigation_quality.py',
                 'investigation_arms.py', 'investigation_extensions.py', 'investigation_scoring.py'):
        shutil.copyfile(source / 'evaluation' / name, output / 'implementation' / name)
    shutil.copyfile(registry, output / 'extension-inventory.json')
    shutil.copyfile(Path(__file__), output / 'operator.py')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    (output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
    return {'inventory_sha256': sha(output / 'inventory.json'), **binding}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'materials', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--repo', action='append', default=[])
    args = parser.parse_args()
    print(json.dumps(run(args.source.resolve(), args.materials.resolve(), args.output.resolve(),
        {key: Path(value) for key, value in (r.split('=', 1) for r in args.repo)})))
