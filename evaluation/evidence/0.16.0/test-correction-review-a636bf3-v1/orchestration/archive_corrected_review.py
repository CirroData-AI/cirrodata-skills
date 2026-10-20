from pathlib import Path
import hashlib
import json
import shutil
import subprocess

temporary = Path(__file__).resolve().parent
project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
output = project / 'evaluation/evidence/0.16.0/test-correction-review-a636bf3-v1'
assert not output.exists()
output.mkdir()
def copy(source, relative):
    target = output / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
reviews = []
for role in ('fe', 'be'):
    workspace = temporary / role
    report = json.loads((workspace / 'report.json').read_text())
    run = workspace / 'runs' / report['run_id']
    assert report['strict_patch_ready'] == 'passed' and report['review_status'] == 'awaiting_human_review'
    assert report['consumer_control_clean'] and report['target_worktree_unchanged']
    assert not (run / 'localization-review/approved-review.json').exists() and not (run / 'candidate').exists()
    previous = report['previous_validation_failed']
    prior = Path(previous['path'])
    archived = project / 'evaluation/evidence/0.16.0/runtime-regression-failed-a636bf3-v1' / role / 'run/patch-verification/patch-verification-report.json'
    assert hashlib.sha256(prior.read_bytes()).hexdigest() == previous['sha256'] == hashlib.sha256(archived.read_bytes()).hexdigest()
    repo = temporary / f'{role}-baseline'
    assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
    assert subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip() == report['baseline']
    for path in run.rglob('*'):
        if path.is_file():
            copy(path, Path(role) / 'run' / path.relative_to(run))
    for path in (workspace / 'inputs').rglob('*'):
        if path.is_file():
            copy(path, Path(role) / 'inputs' / path.relative_to(workspace / 'inputs'))
    for path in workspace.glob('*.log'):
        copy(path, Path(role) / 'logs' / path.name)
    copy(workspace / 'report.json', Path(role) / 'report.json')
    copy(workspace / 'repo-index/summary.json', Path(role) / 'index-summary.json')
    proposal = json.loads((run / 'localization-review/review-proposal.json').read_text())
    reviews.append({'role': role, 'run_id': report['run_id'], 'original_workspace': str(workspace),
        'baseline': report['baseline'], 'review_token': report['review_token'], 'status': report['review_status'],
        'proposed_production_files': [item['path'] for item in proposal['payload']['source_reviews']],
        'required_tests': [item['path'] for item in proposal['payload']['test_reviews']],
        'read_only_dependencies': report['read_only_dependencies'],
        'prior_failure_sha256': previous['sha256'],
        'index_sha256': {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in sorted((workspace / 'repo-index').glob('*')) if path.is_file()}})
assert not subprocess.check_output(['git', '-C', str(temporary / 'control'), 'status', '--porcelain'])
for name in ('prepare_corrected_review.py', 'archive_corrected_review.py', 'fe-prepare.log', 'be-prepare.log', 'prior-failure-archive-check.log'):
    copy(temporary / name, Path('orchestration') / name)
manifest = {'authoritative': False, 'purpose': 'human_authorized_new_run_test_re_review_only',
    'control_commit': subprocess.check_output(['git', '-C', str(temporary / 'control'), 'rev-parse', 'HEAD'], text=True).strip(),
    'consumer_control_clean': True, 'primary_project_worktree_clean': False,
    'reproduction_unchanged': True, 'cases': reviews,
    'authorization': {'new_runs_and_test_re_review_authorized': True, 'review_tokens_approved': False,
                      'executor_apply_authorized': False, 'doris_commit_authorized': False},
    'candidate_generated': False, 'runtime_executed': False, 'independent_held_out': False, 'release_ready': False,
    'notes': ['Original validation_failed artifacts and archives are unchanged; hashes match the archived failure phase.',
              'Clean local shared checkouts at exact baseline commits were created in a new caller-owned temporary root. Old patched worktrees were not reset or edited.',
              'New index, Context Pack, Manifest and review proposals were generated through the public CLI from an isolated clean a636bf3 control checkout.',
              'FE review requires qt/golden sequential-order consistency and all original results preserved, not just tag existence.',
              'BE review corrects the INT SQL expectation according to exact-baseline promotion evidence, preserves pmod controls and does not claim native INT execution coverage.',
              'Dependency requests fit existing three-file, eleven-context-file and 262144-byte bounds; none grants source or test editing rights.',
              'Review proposals require fresh exact-token approval before narrowing Manifest. Candidate and application gates have not been bypassed.',
              'No prior Candidate or historical patch was used as new-run input. Known failure diagnosis makes these development corrections, not blind evaluation.',
              'These copies are non-authoritative; approval must validate the original caller-owned run.']}
(output / 'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
(output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()))
print(json.dumps(reviews, indent=2))
