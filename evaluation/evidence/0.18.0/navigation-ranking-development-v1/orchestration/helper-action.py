"""Explicitly consume the first generated factory continuation; no path label."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0, str(root))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(root)
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.investigation_guidance import investigation_guidance

base = Path('/private/tmp/v018-navigation-roles-development-v1/investigation')
out = base / 'generated-helper-action'
out.mkdir(exist_ok=False)
workspace = base / 'workspace'
run_id = 'issue-64803-string-split-return'
original = base / 'reports' / (run_id + '.report.json')
source = workspace / 'inputs' / run_id / 'source-report.json'
shutil.copyfile(original, source)
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
report = json.loads(source.read_bytes())
question = next(q for q in report['budget']['hypothesis_schedule']['query_proposals']
                if q.get('question_kind') == 'inspect_written_dependency_target')
def save(name, value):
    with (out / name).open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
selected = prepare_proposal(workspace, run_id, source, source_hash, question['id'], control_root=root)
plan = append_action(workspace, run_id, Path(selected['action_request']), control_root=root)
observed = inspect_next(workspace, run_id, Path(selected['fragment_request']), control_root=root)
assessment = source.parent / 'factory-assessment.json'
with assessment.open('x') as handle:
    handle.write(json.dumps({'outcome': 'inconclusive',
        'observation': 'An indexed helper declaration was read. Receiver/overload binding, assertion semantics, defect coverage and runtime behavior remain unverified.',
        'fragment_report_sha256': observed['sha256']}) + '\n')
result = append_action(workspace, run_id, assessment, parent_sha256=plan['sha256'], control_root=root)
status = investigation_guidance(workspace, run_id, control_root=root, source_path=source, source_sha256=source_hash)
repeat = inspect_next(workspace, run_id, Path(selected['fragment_request']), parent_sha256=observed['sha256'], control_root=root)
assert repeat['report']['round_read_bytes'] == 0 and repeat['report']['fragments'][0]['reused']
assert result['report']['state'] == 'assessed_unreviewed'
assert not status['allowed_files'] and not status['automatic_mutation_authorized']
assert hashlib.sha256(original.read_bytes()).hexdigest() == source_hash
for name, value in [('selection', selected), ('plan', plan), ('read', observed), ('assessment', result),
                    ('status', status), ('repeat', repeat)]:
    save(name + '.json', value)
save('summary.json', {'classification': 'uncommitted_development_assisted_read_not_quality_or_runtime',
    'selection_policy': 'first_generated_written_dependency_question_no_evaluator_path',
    'source_sha256': source_hash, 'proposal_id': question['id'], 'path': question['path'],
    'initial_target_read_status': question['written_dependency']['target_initial_read_status'],
    'physical_second_stage_source_bytes': observed['report']['round_read_bytes'],
    'repeat_source_bytes': 0, 'repeat_cache_bytes': repeat['report']['cache_read_bytes'],
    'interpretation': 'inconclusive', 'permissions': [], 'new_human_approvals': 0,
    'initial_prediction_preserved': True, 'quality_metrics_calculated': False, 'release_ready': False})
print('GENERATED_HELPER_DECLARATION_READ_ASSESSED_UNKNOWN_REPEAT_SOURCE_ZERO', flush=True)
