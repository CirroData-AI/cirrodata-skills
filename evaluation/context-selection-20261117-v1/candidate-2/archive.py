"""Preserve exact checks, all attempts, read costs and the actual gate result."""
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
for name, digest in candidate['sha256'].items():
    assert sha(ROOT / name) == sha(control / name) == digest, name
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain'])
for phase in ('tests', 'gates', 'indexes-replay'):
    completed = json.loads((run / phase / 'completed.json').read_text())
    assert completed['candidate_commit'] == candidate['commit']
    shutil.copytree(run / phase, HERE / 'checks' / phase)
log = (HERE / 'checks/tests/tests.log').read_text()
match = re.search(r'Ran (\d+) tests in ([\d.]+)s\s+OK', log)
assert match, log[-4000:]
comparison = json.loads((HERE / 'comparison.json').read_text())
metrics = comparison['original_metrics']['candidate/shared_role_bridge']
records = []
for path in sorted((HERE / 'checks/indexes-replay/replay/reports').glob('*.report.json')):
    report = json.loads(path.read_text())
    audit = report['budget']['source_context_selection']
    records.append({'case_id': report['run_id'], 'report_sha256': sha(path),
        'context_count': len(report['files']), 'source_bytes': report['budget']['inspected_bytes'],
        'source_reads': report['budget']['inspected_files'],
        'deferred_display_count': audit['deferred_count'],
        'deferred_already_accounted_bytes': audit['deferred_already_accounted_bytes'],
        'fallback_no_inspected_declaration': audit['fallback_no_inspected_declaration']})
assert len(records) == 20
costs = {'unique_fixed_cases': 20, 'frozen_prediction_executions': 20,
    'new_validation_cases': 0, 'diagnostic_prediction_executions': 0, 'index_rebuilds': 0,
    'first_pass_source_bytes_all20': sum(r['source_bytes'] for r in records),
    'deferred_display_already_accounted_bytes_all20': sum(r['deferred_already_accounted_bytes'] for r in records),
    'physical_source_costs_equal_prior_all20': True, 'unit_tests': int(match[1]),
    'unit_suite_seconds': float(match[2]), 'cases': records}
assert costs['first_pass_source_bytes_all20'] == comparison['first_pass_source_bytes_all20']
summary = {'format': 'context-selection-decision/v1', 'candidate_commit': candidate['commit'],
    'unit_tests_passed': int(match[1]), 'engineering_checks_passed': True,
    'original9': metrics, 'lost_complete_hits': comparison['lost_complete_hits'],
    'acceptance': comparison['acceptance'], 'engineering_progress_passed': comparison['engineering_progress_passed'],
    'all20_attempts_preserved': True, 'new_independent_labels_required': False,
    'no_new_context_paths': True, 'candidate_accepted_for_development': comparison['engineering_progress_passed'],
    'release_ready': False, 'formal_thresholds_changed': False, 'private_labels_read': False}
for name, value in [('execution-costs.json', costs), ('decision.json', summary)]:
    with (HERE / name).open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
print(json.dumps(summary, ensure_ascii=False))
