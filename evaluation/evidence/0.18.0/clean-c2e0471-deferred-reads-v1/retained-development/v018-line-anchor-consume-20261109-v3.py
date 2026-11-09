"""Operator-select generated questions by kind/order, never evaluator paths."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

control = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0, str(control))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(control)
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.investigation_guidance import investigation_guidance

base = Path('/private/tmp/v018-line-anchor-20261109-v3')
out = base / 'generated-action-exercise'
out.mkdir(exist_ok=False)
workspace = base / 'workspace'
policy = [('issue-50939-numeric-date-cast', 'inspect_deferred_operation_declaration', 8),
          ('issue-51168-create-view-analysis', 'inspect_written_dependency_target', 3),
          ('issue-64803-string-split-return', 'inspect_written_dependency_target', 1)]

def save(name, value):
    with (out / name).open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

rows = []
for run_id, kind, limit in policy:
    original = base / (run_id + '.report.json')
    source = workspace / 'inputs' / run_id / 'source-report.json'
    shutil.copyfile(original, source)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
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
        with assessment.open('x') as handle:
            handle.write(json.dumps({'outcome': 'inconclusive',
                'observation': 'The exact generated declaration was read. Source responsibility, test semantics and runtime reachability remain unreviewed.',
                'fragment_report_sha256': observed['sha256']}) + '\n')
        result = append_action(workspace, run_id, assessment, parent_sha256=plan['sha256'], control_root=control)
        guidance = investigation_guidance(workspace, run_id, control_root=control, source_path=source, source_sha256=source_hash)
        assert result['report']['state'] == 'assessed_unreviewed'
        assert not guidance['allowed_files'] and not guidance['automatic_mutation_authorized']
        for suffix, value in [('selection', selected), ('plan', plan), ('read', observed), ('assessment', result), ('status', guidance)]:
            save(f'{run_id}-{number}-{suffix}.json', value)
        rows.append({'case_id': run_id, 'proposal_id': question['id'], 'path': question['path'],
            'source_bytes': observed['report']['round_read_bytes'], 'request': question['fragment_request'],
            'interpretation': 'unreviewed', 'allowed_files': [], 'required_tests': []})
        action_parent, fragment_parent = result['sha256'], observed['sha256']
        print(run_id, number, question['path'], 'READ_ASSESSED_UNKNOWN', flush=True)
    repeat = inspect_next(workspace, run_id, Path(selected['fragment_request']), parent_sha256=fragment_parent, control_root=control)
    assert repeat['report']['round_read_bytes'] == 0 and repeat['report']['fragments'][0]['reused']
    save(run_id + '-repeat-read.json', repeat)
    assert hashlib.sha256(original.read_bytes()).hexdigest() == source_hash
save('summary.json', {'classification': 'development_controlled_read_not_runtime_or_quality_acceptance',
    'selection_policy': policy, 'cases': rows, 'initial_predictions_preserved': True,
    'automatic_execution_by_product': False, 'operator_explicit_read_only_selection': True,
    'new_human_approvals': 0, 'quality_metrics_calculated': False, 'release_ready': False})
print('ALL_GENERATED_TARGETS_READ_ASSESSED_UNKNOWN_REPEAT_SOURCE_BYTES_ZERO', flush=True)
