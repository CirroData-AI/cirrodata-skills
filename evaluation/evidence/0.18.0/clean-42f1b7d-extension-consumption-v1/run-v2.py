import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONTROL = ROOT / 'control'
EXPECTED = '42f1b7dfdb60b7a083202c8ba1e2cefbf3952332'
sys.path.insert(0, str(CONTROL))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def clean():
    assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
    assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])

def write(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def run():
    clean()
    archive = CONTROL / 'evaluation/evidence/0.18.0/clean-98c83ab-v1'
    for row in json.loads((archive / 'quality/portable-bindings.json').read_bytes())['files']:
        source = archive / row['archive_path']
        assert sha(source) == row['sha256'] and source.stat().st_size == row['size_bytes']
        target = ROOT / row['original_relative_path']
        assert target.resolve().is_relative_to(ROOT)
        if target.exists():
            assert sha(target) == row['sha256']
        else:
            assert not target.resolve().is_relative_to(CONTROL)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as handle:
                handle.write(source.read_bytes())
    output = ROOT / 'consumer-review'
    output.mkdir(exist_ok=False)
    for name in ('baseline.json', 'candidate.json'):
        shutil.copyfile(archive / 'quality' / name, output / name)
    import evaluation.investigation_quality as quality_module
    import evaluation.review_batches as batches
    from evaluation.investigation_arms import BoundReader
    from evaluation.review_consumption import consume_reviews
    for module in (quality_module, batches):
        assert Path(module.__file__).resolve().is_relative_to(CONTROL)
    packet = CONTROL / 'evaluation/global-investigation-labels-v4'
    summary = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
    approved = packet / 'review-submissions/2026-11-08-filled-delta-approved-v1'
    def pref(path):
        return {'path': str(path.relative_to(packet)), 'sha256': sha(path)}
    def ref(path):
        return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}
    repos = {
        '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537': Path('/private/tmp/v018-protocol-build.Q96p9J/doris31'),
        '5dbec55b399c2c4323f565bb2c6745cacb574416': Path('/private/tmp/v018-protocol-build.Q96p9J/doris41'),
        'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c': Path('/private/tmp/v018-domain-sources.bsqUS5/doris403'),
        '4a9956e0a9355407b0388001b1f1d7c70ea22cd0': Path('/private/tmp/v018-domain-sources.bsqUS5/doris_master_reported'),
        'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36': Path('/private/tmp/v018-clean-758b02e.t399O5/doris40')}
    batch_ref, receipt_ref = pref(approved / 'batch.json'), pref(approved / 'receipt.json')
    base_args = {'repositories': repos, 'review_batch_ref': batch_ref}
    pending = consume_reviews(packet, summary, sha(summary), **base_args)
    assert pending['structured_labels_verified'] == 6 and pending['independent_responses'] == 13
    accepted = consume_reviews(packet, summary, sha(summary), review_receipt_ref=receipt_ref, **base_args)
    assert accepted['structured_labels_verified'] == 10 and accepted['independent_responses'] == 17
    quality = quality_module.evaluate(ROOT, packet, summary, sha(summary),
        ref(output / 'baseline.json'), ref(output / 'candidate.json'),
        ref(CONTROL / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        ref(CONTROL / 'evaluation/global-investigation-v1/input-lock.json'),
        review_receipt_ref=receipt_ref, **base_args)
    assert quality['status'] == 'blocked' and not quality['quality_metrics_calculated']
    assert quality['scored_autonomous_cases'] == 5 and quality['attempt_denominator'] == 17
    state = batches.consume_batch(BoundReader(packet), batch_ref, repos, receipt_ref)
    batch = json.loads((approved / 'batch.json').read_bytes())
    followup = batches.make_batch(BoundReader(packet), [pref(approved / 'approved-anchor.json')], batch['proposals'], repos)
    assert {r['item_id'] for r in followup['changes']} == set(state['unknown_items'])
    assert len(followup['changes']) == 6
    assert all((r['after'] or r['before'])['field'] == 'case_decision' for r in followup['changes'])
    try:
        receipt = json.loads((approved / 'receipt.json').read_bytes())
        batches.receipt_decisions({**receipt, 'batch_sha256': '0'*64}, batch)
        raise AssertionError('stale receipt accepted')
    except ValueError:
        pass
    for name, data in [('pending.json', pending), ('consumption.json', accepted),
                       ('quality.json', quality), ('next-batch.json', followup)]:
        write(output / name, data)
    for name in ('baseline.json', 'candidate.json'):
        assert sha(output / name) == sha(archive / 'quality' / name)
    clean()
    write(output / 'acceptance.json', {'status': 'engineering_consumption_passed_quality_blocked',
        'consumer_commit': EXPECTED, 'consumer_worktree_clean_before_and_after': True,
        'existing_approved_responsibilities_reused': True, 'unknown_did_not_become_approved': True,
        'old_predictions_regenerated_or_overwritten': False,
        'followup_changes_only_unconfirmed': 6, 'confirmed_facts_requested_again': 0,
        'mismatched_batch_receipt_rejected': True,
        'original_attempt_denominator': 17, 'original_source_labels_consumed': 10,
        'independent_responses': 17, 'scorable_autonomous_cases': 5,
        'quality_metrics_calculated': False, 'release_ready': False,
        'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False,
        'runtime_executed': False, 'doris_source_modified': False,
        'baseline_manifest_sha256': sha(output / 'baseline.json'),
        'candidate_manifest_sha256': sha(output / 'candidate.json'), 'orchestrator_sha256': sha(Path(__file__))})
    print(json.dumps(json.loads((output / 'acceptance.json').read_bytes())))

if __name__ == '__main__':
    run()
