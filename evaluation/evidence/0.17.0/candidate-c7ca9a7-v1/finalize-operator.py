from pathlib import Path
import difflib
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
WORKSPACE = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay')
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OUT = Path('/private/tmp/v017-candidates-zb2dzbp3')
SCRATCH = OUT / 'scratch-68716'
def load(path):
    return json.loads(path.read_bytes())
def dump(path, value):
    assert not path.exists(), f'preserve existing output: {path}'
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args, cwd=REPO):
    return subprocess.check_output(['git', *args], cwd=cwd).decode().strip()
assert not git('status', '--porcelain')
assert not git('status', '--porcelain', cwd=ROOT)
control = git('rev-parse', 'HEAD', cwd=ROOT)
assert control.startswith('c7ca9a7')
old = {str(p): sha(p) for p in (ROOT / 'evaluation/evidence').rglob('*') if p.is_file()}
parents = {}
for issue in (68716, 69490):
    run = WORKSPACE / 'runs' / f'development-{issue}-41-v4'
    manifest = load(run / 'patch-apply/patch-edit-manifest.json')
    paths = [run / 'patch-apply/patch-edit-manifest.json', Path(manifest['inputs']['localization_review'])]
    paths += [Path(manifest['inputs'][key]) for key in ('patch_plan', 'context_pack', 'spec_change', 'evidence')]
    paths += [run / 'repair-cycle-input.json', run / 'agent-patch-loop/loop-state.json']
    for path in paths:
        parents[str(path)] = sha(path)

run = WORKSPACE / 'runs/development-68716-41-v4'
manifest = load(run / 'patch-apply/patch-edit-manifest.json')
paths = manifest['allowed_files'] + manifest['allowed_test_files']
patch = []
for path in paths:
    before = (REPO / path).read_bytes().decode('utf-8')
    after = (SCRATCH / path).read_bytes().decode('utf-8')
    assert before != after
    patch.append(f'diff --git a/{path} b/{path}\n')
    patch.extend(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                                    fromfile='a/' + path, tofile='b/' + path))
patch_path = run / 'candidate/candidate.patch'
assert not patch_path.exists()
patch_path.write_bytes(''.join(patch).encode('utf-8'))
semantics = [
    {'id': 'rightmost_delimiter', 'kind': 'correctness',
     'description': 'Negative counts locate non-overlapping delimiter occurrences from the right; self-overlap must match BE execution.'},
    {'id': 'fold_execute_column', 'kind': 'regression',
     'description': 'Use the approved literal fold-on/fold-off and real column assertions, not equality-only checks.'},
    {'id': 'unchanged_controls', 'kind': 'invariant',
     'description': 'Preserve positive counts, ordinary separators, too-few occurrences, and NULL propagation; all eight approved expected rows remain exact.'},
]
refs = [item['id'] for item in semantics]
draft = {'decision': 'propose_patch',
    'root_cause': 'StringArithmetic.substringIndex always splits from the left before selecting negative-count components. For aaa/aa/-1, left scanning consumes the delimiter at index 0 and returns a, whereas a right-side search consumes index 1 and returns the empty suffix. Select non-overlapping occurrences from the requested side, with a widened absolute count to avoid Integer.MIN_VALUE overflow.',
    'evidence_refs': [str(run / 'evidence.yaml'), str(run / 'localization-review/approved-review.json'), paths[0], paths[1]],
    'source_policy': {'historical_fix_used': False, 'prior_run_candidate_used': False},
    'modifications': [
        {'path': paths[0], 'intent': 'Search delimiters from the requested direction and preserve return type and not-enough-occurrences behavior.', 'semantic_refs': ['rightmost_delimiter', 'unchanged_controls']},
        {'path': paths[1], 'intent': 'Add the reviewed row and all eight exact approved queries before existing cleanup; use statement-local hints without changing session settings.', 'semantic_refs': refs},
        {'path': paths[2], 'intent': 'Append the eight reviewed golden sections, preserving one empty-string row separately from zero rows and keeping NULL as backslash-N.', 'semantic_refs': refs}],
    'semantic_change': {
        'before': 'Negative literal folding chooses left-split occurrences and returns a for the overlapping aaa/aa boundary, unlike BE and column execution.',
        'after': 'Candidate uses directional full-width delimiter searches and authors all eight approved literal/column/control SQL and golden pairs; runtime results remain unverified.',
        'invariants': ['Only the approved FE method, suite, and golden are changed; BE is read-only.',
                       'Positive counts, insufficient occurrences, empty delimiters, result type and nullable propagation retain their contracts.',
                       'No runtime claim: expected golden rows are reviewed oracle data, not captured execution.']},
    'semantic_items': semantics,
    'test_coverage': [{'semantic_ref': item['id'], 'tests': manifest['required_tests'],
        'rationale': item['description'] + ' Covered by the eight exact reviewed tags in the existing suite/golden, still awaiting runtime validation.'} for item in semantics],
    'expected_tests': manifest['required_tests'], 'blockers': []}
dump(run / 'candidate/patch-proposal-input.json', draft)

run = WORKSPACE / 'runs/development-69490-41-v4'
manifest = load(run / 'patch-apply/patch-edit-manifest.json')
dump(run / 'candidate/patch-proposal-input.json', {
    'decision': 'blocked',
    'root_cause': 'EliminateLimitUnderApply removes every correlated limit, discarding zero, OFFSET and row-membership restrictions. The read-only companion EliminateSortUnderApply also unconditionally strips direct/projected sorts. Simply retaining the limit avoids this deletion but does not establish that remaining correlated LIMIT/OFFSET/ORDER BY plans can be decorrelated and executed with all eight approved result assertions.',
    'evidence_refs': [str(run / 'evidence.yaml'), str(run / 'localization-review/approved-review.json'),
        manifest['allowed_files'][0],
        'fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateSortUnderApply.java',
        'fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/batch/EliminateUselessPlanUnderApply.java'],
    'source_policy': {'historical_fix_used': False, 'prior_run_candidate_used': False},
    'modifications': [], 'expected_tests': manifest['required_tests'],
    'blockers': ['Insufficient reviewed implementation evidence for a complete success-result Candidate within the one-file scope. A guard-only patch or throwing an unsupported-query error would not satisfy the approved OFFSET, LIMIT 0 and IN top-1 SQL/golden contract. Preserve the Manifest and eight expected assertions; do not expand companions or substitute exception assertions. Further read-only decorrelation/residual-plan investigation and any necessary new scope review are required.']})
assert not (run / 'candidate/candidate.patch').exists()

env = dict(os.environ)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
rows = []
for issue in (68716, 69490):
    run_id = f'development-{issue}-41-v4'
    run = WORKSPACE / 'runs' / run_id
    command = [sys.executable, '-m', 'cirrodata_skills.cli', 'make', '--workspace', str(WORKSPACE),
        'candidate-cycle', f'RUN_ID={run_id}', f'CIRRODATA_REPO={REPO}',
        'BASE_REF=5dbec55b399c2c4323f565bb2c6745cacb574416', 'CANDIDATE_CYCLE_ACTION=finalize']
    with (OUT / f'{issue}-finalize.log').open('x') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'{issue} finalize failed; preserve log'
    decision = load(run / 'agent-patch-loop/attempts/attempt-01-decision.json')
    proposal = load(run / 'patch-proposal/patch-proposal.json')
    quality_path = run / 'candidate-quality/candidate-quality-report.json'
    quality = load(quality_path) if quality_path.is_file() else None
    rows.append({'issue': issue, 'run_id': run_id, 'status': decision['status'],
        'next_action': decision['next_action'], 'proposal_status': proposal['status'],
        'quality_status': quality['status'] if quality else 'not_run_blocked_proposal',
        'patch_sha256': sha(run / 'candidate/candidate.patch') if (run / 'candidate/candidate.patch').exists() else '',
        'quality_blockers': decision['candidate_generation']['attempt']['quality_blockers'],
        'repairs_used': decision['candidate_generation']['attempt']['repairs_used'], 'command': command})
    print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
assert all(sha(Path(path)) == value for path, value in parents.items())
assert all(sha(Path(path)) == value for path, value in old.items())
assert not git('status', '--porcelain') and not git('status', '--porcelain', cwd=ROOT)
dump(OUT / 'candidate-report.json', {'consumer_commit': control, 'cases': rows,
    'baseline': git('rev-parse', 'HEAD'), 'parent_hashes': parents, 'parents_unchanged': True,
    'prior_evidence_files_verified': len(old), 'target_worktree_unchanged': True,
    'executor_authorized': False, 'patch_applied_to_doris': False,
    'runtime_executed': False, 'held_out_claim': False, 'release_ready_claim': False})
shutil.copy2(Path(__file__), OUT / 'finalize-operator.py')
