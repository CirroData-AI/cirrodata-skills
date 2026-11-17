"""Consume frozen public development truth after F1 prediction; never supply labels to it."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess

from cirrodata_skills.file_roles import is_test_path
from evaluation.investigation_scoring import bound_test_evidence, score_separated

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
load = lambda p: json.loads(p.read_text())
protocol = load(HERE / 'protocol.json')
candidate = load(HERE / 'candidate.json')
control = Path(candidate['control'])
assert candidate['protocol_sha256'] == sha(HERE / 'protocol.json')
for ref in protocol['bindings']:
    assert sha(ROOT / ref['path']) == ref['sha256']
for name, digest in candidate['sha256'].items():
    assert sha(control / name) == digest
assert not subprocess.check_output(['git', 'status', '--porcelain'], cwd=control)
old_dir = ROOT / 'evaluation/h1-unbound-helper-20261117/checks/indexes-replay/replay'
new_dir = control.parent / 'indexes-replay/replay'
summary = load(new_dir / 'summary.json')
assert summary['control_commit'] == candidate['commit']
assert summary['labels_consumed_by_predictor'] is False
lock = {r['case_id']: r for r in load(ROOT / 'evaluation/release-gap-20261116/input-lock.json')['cases']}
assert len(summary['cases']) == 20 and {r['case_id'] for r in summary['cases']} == set(lock)
frozen = ROOT / 'evaluation/evidence/0.18.0/rescore-decisions-20261113-v1/quality'
consumption = load(frozen / 'consumption.json')
labels = {r['case_id']: copy.deepcopy(r['structured_label']) for r in consumption['cases']
          if r.get('structured_label')}
review_path = ROOT / 'evaluation/r1-context-review-20261117/returns-gaotianpeng-v1/result.v1.json'
review = load(review_path)
label = labels[review['case_id']]
for item in review['items']:
    if item['classification'] == 'insufficient':
        continue
    label['source_blobs'][item['path']] = item['blob_id']
    key = 'relevant_context_paths' if item['classification'] == 'relevant' else 'unrelated_paths'
    if item['path'] not in label[key]:
        label[key].append(item['path'])
original = load(ROOT / 'evaluation/h1-unbound-helper-20261117/comparison.json')['original_cases']
cases, all20 = [], []


def score(label, report):
    context = copy.deepcopy(report['files'])
    for row in context:
        row['kind'] = 'test' if is_test_path(row['path']) else 'source'
    return score_separated(label, {'context': context, 'test_evidence': bound_test_evidence(context)},
                           5, role_classifier=is_test_path)


for row in summary['cases']:
    cid = row['case_id']
    p = new_dir / 'reports' / (cid + '.report.json')
    current = load(p)
    old = load(old_dir / 'reports' / (cid + '.report.json'))
    assert row['input_sha256'] == lock[cid]['input_sha256']
    assert current['baseline_commit'] == lock[cid]['baseline']
    b = current['budget']
    for k in ('max_files', 'max_terms', 'max_inspected_files', 'max_blob_bytes', 'max_source_bytes'):
        assert b[k] == protocol['first_pass'][k], (cid, k)
    assert b['inspected_bytes'] <= b['max_source_bytes']
    assert b['inspected_files'] + b['golden_files'] <= b['max_inspected_files']
    assert b['total_search_probes'] <= b['max_terms']
    assert len(current['files']) <= b['max_files']
    assert not any(current[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized'))
    nav = b['helper_declaration_catalog']
    assert len(nav['declarations']) + len(nav['files']) <= 512 and nav['retained_bytes'] <= 262144
    assert b['native_companions']['shared_metadata_bytes'] <= 67108864
    all20.append({'case_id': cid, 'report_sha256': sha(p), 'source_bytes': b['inspected_bytes'],
        'previous_source_bytes': old['budget']['inspected_bytes'], 'source_reads': b['inspected_files'],
        'golden_bytes_included': b['golden_bytes'],
        'loaded_metadata_bytes': b['native_companions']['shared_metadata_bytes'],
        'catalog_retained_bytes': nav['retained_bytes'], 'report_bytes': p.stat().st_size,
        'previous_report_bytes': (old_dir / 'reports' / p.name).stat().st_size,
        'files_equal': current['files'] == old['files'], 'budgets_within_original_caps': True})
    if cid not in {r['case_id'] for r in original}:
        continue
    label = labels[cid]
    old_score, current_score = score(label, old), score(label, current)
    known = set(label['source_blobs']) | set(label['relevant_context_paths']) | set(label['unrelated_paths'])
    unknown = sorted({r['path'] for r in current['files']} - known)
    cases.append({'case_id': cid, 'baseline': old_score, 'candidate': current_score,
        'candidate_unknown_context': unknown,
        'source_body_status': {r['path']: r['inspection_status'] for r in current['files'] if r['kind'] == 'source'},
        'source_bytes': b['inspected_bytes'], 'previous_source_bytes': old['budget']['inspected_bytes']})
assert len(cases) == 9
lost = [r['case_id'] for r in cases if r['baseline']['complete_responsibility_hit'] and not r['candidate']['complete_responsibility_hit']]
gained = [r['case_id'] for r in cases if not r['baseline']['complete_responsibility_hit'] and r['candidate']['complete_responsibility_hit']]
noise = sum(r['candidate']['unrelated_files'] for r in cases)
total = sum(r['candidate']['context_files'] for r in cases)
unknown = sum(len(r['candidate_unknown_context']) for r in cases)
assert sum(r['baseline']['complete_responsibility_hit'] for r in cases) == 7
assert (sum(r['baseline']['unrelated_files'] for r in cases), sum(r['baseline']['context_files'] for r in cases)) == (39, 84)
target = next(r for r in cases if r['case_id'] == protocol['target_case'])
checks = {'original_seven_retained': not lost,
    'target_new_complete_hit': protocol['target_case'] in gained,
    'noise_upper_cap': (noise + unknown) * 84 <= 39 * total,
    'original_budgets_all20': True}
result = {'format': 'f1-development-comparison/v1', 'candidate_commit': candidate['commit'],
    'base_commit': protocol['base_commit'], 'protocol_sha256': sha(HERE / 'protocol.json'),
    'first_pass_scoring': 'unchanged_frozen_v2_retrieval_only_not_all_bodies_or_coverage',
    'truth_bindings': [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p)} for p in
        (frozen / 'consumption.json', review_path)],
    'first_pass': {'scorable': 9, 'complete_hits': sum(r['candidate']['complete_responsibility_hit'] for r in cases),
        'known_unrelated': noise, 'context_count': total, 'unclassified_context_count': unknown,
        'noise_lower': noise / total, 'noise_upper': (noise + unknown) / total},
    'lost_complete_hits': lost, 'new_complete_hits': gained, 'target': target,
    'cases': cases, 'physical_costs_all20': all20,
    'source_bytes_all20': sum(r['source_bytes'] for r in all20),
    'source_bytes_original9': sum(r['source_bytes'] for r in cases),
    'acceptance': checks, 'development_accepted': all(checks.values()),
    'followup_merged_into_first_pass': False, 'formal_quality': 'not_evaluated', 'release_ready': False}
p = HERE / 'comparison.json'
assert not p.exists()
p.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: result[k] for k in ('candidate_commit', 'first_pass', 'new_complete_hits', 'lost_complete_hits', 'acceptance', 'development_accepted')}, ensure_ascii=False))
