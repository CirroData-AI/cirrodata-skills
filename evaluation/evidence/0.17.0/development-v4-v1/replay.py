from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
repo = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
frozen = root / 'evaluation/evidence/development-2026-10-24-two-families-v1'
workspace = base / 'replay'
workspace.mkdir()
sys.path.insert(0, str(root))
from cirrodata_skills.index_binding import validate_index
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
old_hashes = {str(p.relative_to(root)): sha(p) for p in (root / 'evaluation/evidence').glob('development-2026-10-24-*/**/*') if p.is_file()}
shutil.copytree('/private/tmp/cirrodata-development-clean-e82022d.4C8R1v/replay/repo-index', workspace / 'repo-index')
baseline = '5dbec55b399c2c4323f565bb2c6745cacb574416'
validate_index(repo, workspace / 'repo-index', baseline)
env = dict(os.environ)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []
def execute(args, output):
    commands.append(args)
    with output.open('x') as stream:
        done = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args], cwd=root, env=env,
                              stdout=stream, stderr=subprocess.STDOUT)
    if done.returncode:
        raise RuntimeError(f'{output}: exit {done.returncode}')

rows = []
for number in (68716, 69490):
    run_id = f'development-{number}-41-v4-dev'
    original = f'development-{number}-41-v1'
    path = workspace / 'inputs' / run_id / 'input.yaml'
    path.parent.mkdir(parents=True)
    path.write_bytes((frozen / 'frozen-inputs-v2' / original / 'input.yaml').read_bytes())
    query = json.loads((frozen / 'replay/runs' / original / 'repair-cycle-input.json').read_text())['query']
    execute(['bootstrap', '--workspace', str(workspace), '--run-id', run_id, '--repo', str(repo),
             '--base-ref', baseline, '--query', query, '--evidence', str(path)], base / f'{number}-bootstrap.log')
    options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={baseline}', f'QUERY={query}',
               'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
               'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144']
    for target, extra in [('init-run', []), ('import-issue-evidence', [f'ISSUE_EVIDENCE={path}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium']),
                          ('cirrodata-patch-plan', []), ('cirrodata-context-pack', []), ('spec-change', []), ('apply-patch-plan', [])]:
        execute(['make', '--workspace', str(workspace), target, *options, *extra], base / f'{number}-{target}.log')
    run = workspace / 'runs' / run_id
    execute(['replay', 'investigate', '--workspace', str(workspace), '--run-id', run_id], run / 'investigation.json')
    manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
    rows.append({'issue': number, 'run_id': run_id, 'input_sha256': sha(path), 'same_input': sha(path) == sha(frozen / 'frozen-inputs-v2' / original / 'input.yaml'),
                 'same_query': json.loads((run / 'repair-cycle-input.json').read_text())['query'] == query,
                 'mode': manifest['mode'], 'allowed_files': manifest['allowed_files'],
                 'pending': manifest.get('semantic_review'), 'required_tests': manifest['required_tests'],
                 'blocked_reasons': manifest['blocked_reasons'], 'manifest_sha256': sha(run / 'patch-apply/patch-edit-manifest.json')})
assert old_hashes == {str(p.relative_to(root)): sha(p) for p in (root / 'evaluation/evidence').glob('development-2026-10-24-*/**/*') if p.is_file()}
assert subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']) == b''
(base / 'comparison.json').write_text(json.dumps({'status': 'development_tree_not_formal', 'cases': rows,
    'prior_evidence_unchanged': True, 'commands': commands, 'doris_worktree_clean': True,
    'candidate_generated': False, 'runtime_executed': False}, indent=2) + '\n')
print(json.dumps(rows, indent=2))
