from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import yaml

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0, str(root))
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.generate_localization_predictions import query_text

control = control_plane_state(root)
assert control['worktree_clean']
repo = base / 'doris41'
before = repository_state(repo)
assert before == {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
workspace = base / 'replay'
registry = base / 'registry'
workspace.mkdir()
env = dict(os.environ)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
cli = [sys.executable, '-m', 'cirrodata_skills.cli']
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
commands = []
def execute(args, log, allow_failure=False):
    commands.append(args)
    with log.open('x') as stream:
        result = subprocess.run([*cli, *args], cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode and not allow_failure:
        raise RuntimeError(f'{log}: exit {result.returncode}')
    return result.returncode

cases = ['development-68716-41-v1', 'development-69490-41-v1']
for case in cases:
    folder = base / 'frozen-inputs' / case
    execute(['evaluation', 'freeze-input', '--workspace', str(registry), '--admission', str(folder / 'admission.json'),
             '--input', str(folder / 'input.yaml'), '--baseline', str(base / 'control.json')], base / (case + '-freeze-input.log'))
execute(['install-skills', '--runtime', 'generic', '--target', str(workspace / 'agent-skills')], base / '00-install.log')
execute(['doctor', '--repo', str(repo), '--base-ref', before['head'], '--agent-runtime', 'generic',
         '--generic-skills-root', str(workspace / 'agent-skills')], base / '01-doctor.log')
results = []
for index, case in enumerate(cases):
    folder = base / 'frozen-inputs' / case
    input_path = workspace / 'inputs' / case / 'input.yaml'
    input_path.parent.mkdir(parents=True)
    input_path.write_bytes((folder / 'input.yaml').read_bytes())
    value = yaml.safe_load(input_path.read_text())
    query = query_text(value).replace('\n', ' ')
    logs = base / 'logs' / case
    logs.mkdir(parents=True)
    execute(['bootstrap', '--workspace', str(workspace), '--run-id', case, '--repo', str(repo),
             '--base-ref', before['head'], '--query', query, '--evidence', str(input_path)], logs / '02-bootstrap.log')
    options = [f'RUN_ID={case}', f'CIRRODATA_REPO={repo}', f'BASE_REF={before["head"]}', f'QUERY={query}',
        'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
        'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144']
    def make(target, label, extra=(), allow_failure=False):
        return execute(['make', '--workspace', str(workspace), target, *options, *extra], logs / (label + '.log'), allow_failure)
    make('init-run', '03-init')
    make('import-issue-evidence', '04-import', [f'ISSUE_EVIDENCE={input_path}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium'])
    if index == 0:
        make('repo-index', '05-index')
    code = make('cirrodata-patch-plan', '06-plan', allow_failure=True)
    run = workspace / 'runs' / case
    if code:
        assert (run / 'patch-planning-failure.json').is_file(), 'Unclassified operator error: preserve and stop'
        execute(['evaluation', 'freeze-blocker', '--workspace', str(registry), '--case-id', case,
                 '--source-workspace', str(workspace), '--producer-repo', str(root)], logs / '07-freeze-blocker.log')
        failure = json.loads((run / 'patch-planning-failure.json').read_text())
        results.append({'case_id': case, 'kind': 'planning_blocked', 'code': failure['code'], 'message': failure.get('message')})
        continue
    make('cirrodata-context-pack', '07-context')
    make('spec-change', '08-spec')
    make('apply-patch-plan', '09-manifest')
    make('validate-artifacts-strict', '10-strict', ['ARTIFACT_PROFILE=patch-ready'])
    make('snapshot-run', '11-snapshot')
    paths = [run / 'patch-plan.json', run / 'context-pack/context-pack.json', run / 'patch-apply/patch-edit-manifest.json']
    plan, context, manifest = [json.loads(p.read_text()) for p in paths]
    assert repository_state(repo) == before and control_plane_state(root) == control
    prediction = {'schema_version': 'cirrodata.localization-prediction/v1', 'case_id': case,
        'control_plane_version': '0.16.1', 'prediction_kind': 'repository_bound_full_artifact_replay',
        'generation': {'generator_version': 'development-68716-69490-operator-v1',
            'control_plane_commit': control['head'], 'control_plane_state_sha256': control['state_sha256'],
            'control_plane_worktree_clean': True, 'localization_rules_sha256': sha(root / 'knowledge-map/localization-rules.yaml'),
            'selected_rule_ids': [c['id'] for c in plan.get('candidate_root_causes', [])],
            'repository': {'base_ref': before['head'], 'branch': 'branch-4.1'}},
        'source_policy': {'labels_read_before_prediction': False, 'historical_patch_used': False},
        'source_artifacts': [{'path': p.relative_to(workspace).as_posix(), 'sha256': sha(p)} for p in paths],
        'manifest': {'decision': manifest['localization']['decision'], 'allowed_files': manifest['allowed_files'],
            'required_tests': manifest['required_tests'], 'worktree_unchanged_before_executor': True},
        'context': {'production_files': manifest['allowed_files'], 'total_bytes': context_path.stat().st_size if (context_path := paths[1]) else 0},
        'outcome': {'blocker_category': 'none' if manifest['mode'] == 'patch_manifest' else 'localization_insufficient',
            'final_verification_status': 'not_executed', 'compile_status': 'not_executed', 'targeted_regression_status': 'not_executed'}}
    prediction_path = base / (case + '-prediction.json')
    prediction_path.write_text(json.dumps(prediction, indent=2) + '\n')
    execute(['evaluation', 'freeze-prediction', '--workspace', str(registry), '--case-id', case,
             '--prediction', str(prediction_path), '--source-workspace', str(workspace), '--producer-repo', str(root)], logs / '12-freeze-prediction.log')
    results.append({'case_id': case, 'kind': 'manifest_prediction', 'manifest': prediction['manifest'], 'mode': manifest['mode']})
assert repository_state(repo) == before and control_plane_state(root) == control
execute(['evaluation', 'summary', '--workspace', str(registry)], base / 'summary.log')
(base / 'first-replay-report.json').write_text(json.dumps({'status': 'completed', 'control': control, 'repository': before,
    'target_and_control_unchanged': True, 'cases': results, 'public_solution_known': True,
    'agent_not_blind_to_public_analysis': True, 'producer_input_excludes_public_analysis_and_labels': True,
    'candidate_generated': False, 'runtime_executed': False, 'held_out_claim': False, 'commands': commands}, indent=2) + '\n')
print(json.dumps(results, indent=2))
