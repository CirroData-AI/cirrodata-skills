from pathlib import Path
import hashlib
import json
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
git = lambda *args: subprocess.check_output(['git', '-C', str(root), *args])
assert not git('status', '--porcelain')
commit = git('rev-parse', 'HEAD').decode().strip()
assert commit.startswith('1671c70')
reports = [json.loads((base / (role + '-v2') / 'report.json').read_text()) for role in ('fe', 'be')]
assert all(item['status'] == 'passed' and item['consumer_commit'] == commit for item in reports)
log = (base / 'clean-engineering-gates.log').read_text()
assert 'Ran 530 tests' in log and '\nOK\n' in log
assert 'Post-release documentation and tag state are consistent.' in log
out = root / 'evaluation/evidence/0.16.1' / ('manifest-clean-' + commit[:7] + '-v1')
assert not out.exists(), 'Never overwrite frozen evidence'
out.mkdir(parents=True)

def copy(source, relative):
    target = out / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    assert not source.is_symlink() and source.is_file()
    shutil.copyfile(source, target)

for name in ('formal_replay.py', 'formal_replay_v2.py', 'formal_replay_v2.adaptations.json',
             'audit_committed_evidence.py', 'archive_formal.py', 'committed-evidence-audit.json',
             'clean-engineering-gates.log', 'clean-evaluation-gates.log', 'localization.json',
             'non-regression.json', 'index-ranking.json', 'clue-impact.json'):
    copy(base / name, 'audit/' + name)
for path in sorted((base / 'cohort-predictions').glob('*.json')):
    copy(path, 'audit/cohort-predictions/' + path.name)
for role in ('fe', 'be'):
    copy(base / (role + '-driver.log'), 'failed-v1/' + role + '-driver.log')
    for path in sorted((base / role).glob('*.log')):
        copy(path, 'failed-v1/' + role + '/' + path.name)
    copy(base / role / 'inputs/input.yaml', 'failed-v1/' + role + '/input.yaml')
    workspace = base / (role + '-v2')
    for path in sorted(workspace.glob('*.log')):
        copy(path, role + '/logs/' + path.name)
    copy(workspace / 'report.json', role + '/report.json')
    copy(workspace / 'repo-index/summary.json', role + '/index-summary.json')
    for directory in ('inputs', 'runs'):
        for path in sorted((workspace / directory).rglob('*')):
            if path.is_file():
                copy(path, role + '/' + str(path.relative_to(workspace)))
manifest = {
    'schema_version': 'cirrodata.commit-bound-manifest-validation/v1', 'status': 'passed',
    'consumer_commit': commit, 'source_dirty_during_replay': False,
    'control_clean_before_after': True, 'target_worktrees_unchanged': True,
    'formal_context_pack_manifest_cases': 2, 'strict_patch_ready_passed': 2,
    'engineering_tests_passed': 530, 'development_cohort_cases': 9,
    'index_controlled_cases': 4, 'clue_controlled_families': 2,
    'input_bytes_unchanged': True, 'indexes_regenerated_and_commit_tree_content_bound': True,
    'failed_v1_operator_path_error_preserved': True,
    'old_approvals_reused': False, 'candidate_generated': False,
    'patch_applied': False, 'doris_runtime_executed': False,
    'independent_held_out': False, 'version_bumped': False, 'published': False,
    'cases': [{key: report[key] for key in ('role', 'run_id', 'baseline', 'allowed_files', 'required_tests',
               'strict_patch_ready', 'same_default_scope_and_required_tests_as_previous', 'scope_boundary')}
              for report in reports],
    'limitations': [
        'Default rule-selected scope is compared separately from historical human-approved narrowing.',
        'FE default scope has three implementation candidates; the previous one-file approval is not transferred.',
        'No new runtime/fail-before/pass-after execution, Candidate or Executor approval is claimed.',
        'Nine-case development evaluator is not a full Context Pack/Manifest evaluator.',
        'Index JSONL hashes and summaries are retained; large indexes can be rebuilt from the exact source baseline.',
        'Release convergence, version bump, packaging/readiness and fresh dual-role approval remain separate steps.',
    ],
}
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
paths = sorted(path for path in out.rglob('*') if path.is_file())
(out / 'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' +
    path.relative_to(out).as_posix() + '\n' for path in paths))
print(json.dumps({'archive': str(out), 'members': len(paths), 'status': 'passed'}, indent=2))
