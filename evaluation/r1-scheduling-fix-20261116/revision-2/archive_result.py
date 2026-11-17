"""Archive the single exact follow-up run without changing old experiments."""
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
candidate = json.loads((HERE / 'candidate.json').read_text())
control = Path(candidate['control'])
run = control.parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def save(name, value):
    target = HERE / name
    assert not target.exists(), str(target)
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

for name, digest in candidate['sha256'].items():
    assert sha(control / name) == digest
    assert sha(ROOT / name) == digest
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain'])
for phase in ('tests', 'gates', 'indexes-replay'):
    completed = json.loads((run / phase / 'completed.json').read_text())
    assert completed['candidate_commit'] == candidate['commit']
    shutil.copytree(run / phase, HERE / 'checks' / phase)
log = (HERE / 'checks/tests/tests.log').read_text()
match = re.search(r'Ran (\d+) tests in ([\d.]+)s\s+OK', log)
assert match, log[-3000:]
comparison = json.loads((HERE / 'comparison.json').read_text())
metrics = comparison['original_metrics']['r1_scheduling_fix/shared_role_bridge']
reports = HERE / 'checks/indexes-replay/replay/reports'
previous = ROOT / 'evaluation/release-gap-20261116/candidate-2/checks/indexes-replay/replay/reports'
rows = []
for path in sorted(reports.glob('*.report.json')):
    report = json.loads(path.read_text())
    old = json.loads((previous / path.name).read_text())
    rows.append({'case_id': report['run_id'], 'report_sha256': sha(path),
                 'source_bytes': report['budget']['inspected_bytes'],
                 'prior_source_bytes': old['budget']['inspected_bytes'],
                 'context_changed': [(r['path'], r['inspection_status']) for r in report['files']]
                     != [(r['path'], r['inspection_status']) for r in old['files']]})
assert len(rows) == 20
save('execution-costs.json', {'unique_fixed_cases': 20, 'frozen_prediction_executions': 20,
    'diagnostic_replays': 0, 'index_rebuilds': 0,
    'first_pass_inspected_bytes_all20': sum(r['source_bytes'] for r in rows),
    'prior_candidate2_inspected_bytes_all20': sum(r['prior_source_bytes'] for r in rows),
    'unit_suite_count': int(match[1]), 'unit_suite_seconds': float(match[2]), 'cases': rows})
source = reports / 'issue-51168-create-view-analysis.report.json'
report = json.loads(source.read_text())
selected = [r for r in report['files'] if r['path'].endswith('/BindExpression.java')]
scored = next(r for r in comparison['cases'] if r['case_id'] == report['run_id'])
save('source-chain-result.json', {'case_id': report['run_id'], 'report_sha256': sha(source),
    'target_in_final_context': bool(selected), 'inspection_status': [r['inspection_status'] for r in selected],
    'blob_id': [r['blob_id'] for r in selected], 'inspected_bytes': report['budget']['inspected_bytes'],
    'complete_source_top5_hit': scored['scores']['r1_scheduling_fix/shared_role_bridge']['source_responsibility_hit'],
    'initial_budget_unchanged': True, 'subsequent_fragment_hit_reclassified_as_initial': False,
    'permission_authorized': False})
save('decision.json', {'candidate_commit': candidate['commit'], 'engineering_checks_passed': True,
    'unit_suite_count': int(match[1]), 'original9': metrics,
    'new_complete_hits': comparison['new_complete_hits'], 'lost_complete_hits': comparison['lost_complete_hits'],
    'acceptance': comparison['acceptance'], 'engineering_progress_passed': comparison['engineering_progress_passed'],
    'release_ready': False, 'formal_quality_thresholds_changed': False,
    'private_62746_labels_read': False, 'original_two_candidate_scope_rewritten': False,
    'behavior_refinements_after_frozen20_scoring': 0})
print(json.dumps({'tests': int(match[1]), 'complete_hits': metrics['complete_hits'],
    'progress_passed': comparison['engineering_progress_passed'], 'release_ready': False}))
