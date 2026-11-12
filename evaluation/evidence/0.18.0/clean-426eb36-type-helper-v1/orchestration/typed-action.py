"""Explicit first generated typed visitor read, not an automatic traversal proof."""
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

base = Path('/private/tmp/v018-clean-426eb36.oVSUtc/investigation')
workspace = base / 'workspace'
run_id = 'historical-auth-61631-v1'
original = base / 'reports' / (run_id + '.report.json')
source = workspace / 'inputs' / run_id / 'typed-source-report.json'
shutil.copyfile(original, source)
digest = hashlib.sha256(source.read_bytes()).hexdigest()
report = json.loads(source.read_bytes())
question = next(q for q in report['budget']['hypothesis_schedule']['query_proposals']
    if q.get('written_dependency', {}).get('target_symbol', '').startswith('visit')
    and any(r['role'] == 'formal_parameter' for r in q.get('written_dependency', {})
            .get('type_reference_evidence', {}).get('roles', [])))
selected = prepare_proposal(workspace, run_id, source, digest, question['id'], control_root=root)
plan = append_action(workspace, run_id, Path(selected['action_request']), control_root=root)
observed = inspect_next(workspace, run_id, Path(selected['fragment_request']), control_root=root)
assessment = source.parent / 'typed-assessment.json'
with assessment.open('x') as stream:
    stream.write(json.dumps({'outcome': 'inconclusive',
        'observation': 'A generated typed visitor declaration was explicitly read. The parameter spelling does not prove permission traversal, runtime dispatch, necessary companion status or defect ownership.',
        'fragment_report_sha256': observed['sha256']}) + '\n')
result = append_action(workspace, run_id, assessment, parent_sha256=plan['sha256'], control_root=root)
status = investigation_guidance(workspace, run_id, control_root=root, source_path=source, source_sha256=digest)
repeat = inspect_next(workspace, run_id, Path(selected['fragment_request']), parent_sha256=observed['sha256'], control_root=root)
assert repeat['report']['round_read_bytes'] == 0 and repeat['report']['fragments'][0]['reused']
assert result['report']['state'] == 'assessed_unreviewed'
assert not status['allowed_files'] and not status['automatic_mutation_authorized']
assert hashlib.sha256(original.read_bytes()).hexdigest() == digest
out = base / 'generated-typed-action'; out.mkdir()
values = [('selection', selected), ('plan', plan), ('read', observed), ('assessment', result), ('status', status), ('repeat', repeat)]
for name, value in values:
    with (out / (name + '.json')).open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
with (out / 'summary.json').open('x') as stream:
    stream.write(json.dumps({'classification': 'clean_commit_bound_assisted_read_not_quality_approval',
        'selection_policy': 'first_generated_visit_member_with_written_formal_type_no_evaluator_path',
        'proposal_id': question['id'], 'path': question['path'], 'source_sha256': digest,
        'source_bytes': observed['report']['round_read_bytes'], 'repeat_source_bytes': 0,
        'repeat_cache_bytes': repeat['report']['cache_read_bytes'], 'interpretation': 'inconclusive',
        'initial_prediction_preserved': True, 'permissions': [], 'new_human_approvals': 0,
        'quality_metrics_calculated': False, 'release_ready': False}, indent=2) + '\n')
print('TYPED_VISITOR_READ_UNKNOWN_REPEAT_SOURCE_ZERO', flush=True)
