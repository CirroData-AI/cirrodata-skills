"""Consume unchanged actual approvals only after exact-control reports are sealed."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
EXPECTED = '98c83abe94f3d8b9cdf8d246cadd81a8d0bed9af'
sys.path.insert(0, str(CONTROL))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
from evaluation.investigation_quality import evaluate
from evaluation.review_consumption import consume_reviews
from evaluation.operators.archive_v018_business_development import verify_inventory, diagnose

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_bytes())
def clean():
    assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
    assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])
def ref(path): return {'path': str(path.relative_to(BASE)), 'sha256': sha(path)}

clean()
evidence = BASE / 'investigation/evidence'
verify_inventory(evidence)
assert read(evidence / 'summary.json')['control_commit'] == EXPECTED
out = BASE / 'quality'
out.mkdir(exist_ok=False)
def write(name, value):
    with (out / name).open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
packet = CONTROL / 'evaluation/global-investigation-labels-v4'
source = packet / 'review-submissions/2026-11-06-personal-import-v2'
summary = source / 'summary-v9.json'
labels = packet / 'review-submissions/2026-11-08-context-approved-v1/structured-labels.json'
coverage = packet / 'review-submissions/2026-11-06-coverage-approved-v1/coverage.json'
baseline_source = source / 'baseline.json'
baseline = copy.deepcopy(read(baseline_source))
path_rebases = []
def rebase(value):
    if isinstance(value, dict):
        if set(value) == {'path', 'sha256'}:
            assert value['path'].startswith('evaluation/')
            old = value['path']
            value['path'] = 'control/' + old
            assert sha(BASE / value['path']) == value['sha256']
            path_rebases.append({'old': old, 'new': value['path'], 'sha256': value['sha256']})
        else:
            for item in value.values(): rebase(item)
    elif isinstance(value, list):
        for item in value: rebase(item)
rebase(baseline)
write('baseline.json', baseline)
candidate = {'format': 'investigation-evaluation-arm/v1', 'arm': 'candidate', 'cases': {}}
for cid, prior in baseline['cases'].items():
    result = read(evidence / (cid + '.result.json'))
    assert result['outcome'] == 'report_produced'
    candidate['cases'][cid] = {'control_commit': EXPECTED, 'input': prior['input'],
        'contract': ref(evidence / (cid + '.contract.json')), 'report': ref(evidence / (cid + '.report.json')),
        'result': ref(evidence / (cid + '.result.json')), 'outcome': 'report_produced',
        'provenance': {'summary': ref(evidence / 'summary.json'), 'inventory': ref(evidence / 'inventory.json')}}
write('candidate.json', candidate)
repositories = {
    '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537': Path('/private/tmp/v018-protocol-build.Q96p9J/doris31'),
    '5dbec55b399c2c4323f565bb2c6745cacb574416': Path('/private/tmp/v018-protocol-build.Q96p9J/doris41'),
    'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36': Path('/private/tmp/v018-clean-758b02e.t399O5/doris40'),
}
consumption = consume_reviews(packet, summary, sha(summary), structured_path=labels,
    structured_sha256=sha(labels), repositories=repositories)
write('review-consumption.json', consumption)
quality = evaluate(BASE, packet, summary, sha(summary), ref(out / 'baseline.json'), ref(out / 'candidate.json'),
    ref(CONTROL / 'evaluation/global-investigation-v1/thresholds-v1.json'),
    ref(CONTROL / 'evaluation/global-investigation-v1/input-lock.json'),
    structured_path=labels, structured_sha=sha(labels), coverage_ref=ref(coverage), repositories=repositories)
write('quality.json', quality)
label_map = {row['case_id']: row for row in read(labels)['cases']}
coverage_map = {row['case_id']: row for row in read(coverage)['cases']}
work = []
necessary_diagnostics = []
for row in quality['cases']:
    cid = row['case_id']
    label = label_map.get(cid)
    if row['unclassified_context_paths']:
        report = read(evidence / (cid + '.report.json'))
        blobs = {r['path']: r['blob_id'] for r in report['files']}
        work.append({'case_id': cid, 'existing_source_label_approval': label['human_approval'] if label else None,
            'existing_coverage_approval': coverage_map[cid]['human_approval'] if cid in coverage_map else None,
            'gaps': row['gaps'], 'new_classification_rows': [{'path': path, 'candidate_blob_id': blobs.get(path),
                'classification': None, 'basis': None} for path in row['unclassified_context_paths']],
            'human_approval': None, 'existing_approval_not_revoked': True})
    if label and cid in coverage_map:
        diagnostic = diagnose(read(evidence / (cid + '.report.json')), label)
        necessary_diagnostics.append({'case_id': cid, **diagnostic})
write('context-review-work.json', {'status': 'pending_new_context_classification_not_duplicate_source_approval',
    'control_commit': EXPECTED, 'summary_sha256': sha(summary), 'labels_sha256': sha(labels),
    'coverage_sha256': sha(coverage), 'cases': work, 'labels_enter_prediction_inputs': False,
    'existing_exact_approvals_preserved': True, 'new_approvals_created': False})
write('necessary-path-diagnostics.json', {'control_commit': EXPECTED, 'cases': necessary_diagnostics,
    'frozen_after_all_predictions': True, 'aggregate_quality_calculated': False,
    'unclassified_context_not_assumed_relevant': True})
write('provenance.json', {'control_commit': EXPECTED, 'control_worktree_clean': True,
    'orchestrator_sha256': sha(Path(__file__)), 'summary': ref(summary), 'labels': ref(labels),
    'coverage': ref(coverage), 'original_baseline_manifest': ref(baseline_source),
    'baseline_reference_prefix_rebase_only': path_rebases, 'baseline_prediction_bytes_unchanged': True,
    'candidate': ref(out / 'candidate.json'), 'quality': ref(out / 'quality.json'),
    'frozen_investigation_inventory': ref(evidence / 'inventory.json'),
    'evaluator_implementations': {str(p.relative_to(CONTROL)): sha(p) for p in (
        CONTROL / 'evaluation/investigation_quality.py', CONTROL / 'evaluation/investigation_arms.py',
        CONTROL / 'evaluation/review_consumption.py')},
    'new_human_approvals_created': False, 'runtime_executed': False, 'held_out_claim': False})
clean()
shutil.copyfile(Path(__file__), out / Path(__file__).name)
write('inventory.json', {'files': [{'path': p.name, 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
    for p in sorted(out.iterdir()) if p.is_file()]})
print(json.dumps({k: quality[k] for k in ('status', 'independent_responses', 'structured_labels_verified',
    'scored_autonomous_cases', 'scored_assisted_cases', 'quality_metrics_calculated')}, ensure_ascii=False))
