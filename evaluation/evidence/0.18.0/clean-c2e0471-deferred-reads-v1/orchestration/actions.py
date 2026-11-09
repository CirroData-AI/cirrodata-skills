"""Explicit ordered selection of generated questions, not evaluator path hints."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

control = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
sys.path.insert(0, str(control))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(control)
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.investigation_guidance import investigation_guidance

commit = 'c2e0471aa54f5b23c101c18d97c6098989594e4b'
def clean():
    assert subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() == commit
    assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

clean()
prediction = base / 'investigation'
assert json.loads((prediction / 'summary.json').read_bytes())['control_commit'] == commit
old_members = json.loads((prediction / 'inventory.json').read_bytes())['files']
for row in old_members:
    assert sha(prediction / row['path']) == row['sha256']
out = base / 'actions'
out.mkdir(exist_ok=False)
workspace = prediction / 'workspace'
policy = [('issue-50939-numeric-date-cast', 'inspect_deferred_operation_declaration', 8),
          ('issue-51168-create-view-analysis', 'inspect_written_dependency_target', 3),
          ('historical-auth-67345-v1', 'inspect_written_dependency_target', 2)]
rows = []
for run_id, kind, limit in policy:
    original = prediction / 'reports' / (run_id + '.report.json')
    source = workspace / 'inputs' / run_id / 'source-report.json'
    shutil.copyfile(original, source)
    source_hash = sha(source)
    report = json.loads(source.read_bytes())
    questions = [q for q in report['budget']['hypothesis_schedule']['query_proposals']
                 if q.get('question_kind') == kind][:limit]
    assert questions, (run_id, kind)
    action_parent = fragment_parent = None
    for number, question in enumerate(questions, 1):
        selected = prepare_proposal(workspace, run_id, source, source_hash, question['id'], control_root=control)
        plan = append_action(workspace, run_id, Path(selected['action_request']), parent_sha256=action_parent, control_root=control)
        observed = inspect_next(workspace, run_id, Path(selected['fragment_request']), parent_sha256=fragment_parent, control_root=control)
        assessment = source.parent / (f'line-assessment-{number}.json')
        save(assessment, {'outcome': 'inconclusive',
            'observation': 'Exact generated declaration fragment read; responsibility, runtime reachability and assertion semantics remain unreviewed.',
            'fragment_report_sha256': observed['sha256']})
        result = append_action(workspace, run_id, assessment, parent_sha256=plan['sha256'], control_root=control)
        guidance = investigation_guidance(workspace, run_id, control_root=control, source_path=source, source_sha256=source_hash)
        assert result['report']['state'] == 'assessed_unreviewed'
        assert not guidance['allowed_files'] and not guidance['automatic_mutation_authorized']
        for suffix, value in [('selection', selected), ('plan', plan), ('read', observed), ('assessment', result), ('status', guidance)]:
            save(out / f'{run_id}-{number}-{suffix}.json', value)
        rows.append({'case_id': run_id, 'proposal_id': question['id'], 'path': question['path'],
            'source_bytes': observed['report']['round_read_bytes'], 'request': question['fragment_request'],
            'interpretation': 'unreviewed', 'allowed_files': [], 'required_tests': []})
        action_parent, fragment_parent = result['sha256'], observed['sha256']
        print(run_id, number, question['path'], 'READ_ASSESSED_UNKNOWN', flush=True)
    repeat = inspect_next(workspace, run_id, Path(selected['fragment_request']), parent_sha256=fragment_parent, control_root=control)
    assert repeat['report']['round_read_bytes'] == 0 and repeat['report']['fragments'][0]['reused']
    save(out / (run_id + '-repeat-read.json'), repeat)
    assert sha(original) == source_hash
helper = json.loads((prediction / 'reports/issue-64803-string-split-return.report.json').read_bytes())
gaps = helper['budget']['deferred_written_dependencies']['gaps']
assert any(r['status'] == 'helper_receiver_or_language_binding_unresolved' for r in gaps)
assert not any(r['written_dependency'].get('query_sha256') for r in helper['budget']['deferred_written_dependencies']['candidates'])
save(out / 'unresolved-helper.json', {'observed': 'cross_language_name_collision_not_selected', 'gaps': gaps,
    'assertion_or_golden_proven': False, 'required_tests': []})
for row in old_members:
    assert sha(prediction / row['path']) == row['sha256']
clean()
save(out / 'summary.json', {'control_commit': commit, 'control_clean_before_and_after': True,
    'classification': 'operator_assisted_read_not_runtime_or_quality_acceptance',
    'selection_policy': policy, 'cases': rows, 'initial_predictions_preserved': True,
    'automatic_execution_by_product': False, 'new_human_approvals': 0,
    'quality_metrics_calculated': False, 'release_ready': False})
print('ALL_GENERATED_TARGETS_READ_ASSESSED_UNKNOWN_REPEAT_SOURCE_BYTES_ZERO', flush=True)
