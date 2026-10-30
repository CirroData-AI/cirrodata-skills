from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
CONTROL = BASE / 'control'
WORKSPACE = BASE / 'replay'
RUN_ID = 'development-68716-41-v5'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OUT = BASE / 'v5-candidate-evidence'
SCRATCH = OUT / 'scratch'
sys.path.insert(0, str(CONTROL))
from scripts.patch_executor import parse_patch_paths
from scripts.replay_localization_cohort import control_plane_state, repository_state

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def dump(path, value):
    assert not path.exists(), 'preserve existing output: ' + str(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
prepared = load(OUT / 'prepare-report.json')
assert control_plane_state(CONTROL) == prepared['control']
assert repository_state(REPO) == prepared['repository']
manifest_path = RUN / 'patch-apply/patch-edit-manifest.json'
manifest = load(manifest_path)
assert sha(manifest_path) == prepared['manifest_sha256']
assert not (RUN / 'candidate/candidate.patch').exists()
old_runs = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay/runs')
old = {str(path): sha(path) for path in old_runs.rglob('*') if path.is_file()}
old.update({str(path): sha(path) for path in (ROOT / 'evaluation/evidence').rglob('*') if path.is_file()})
# Git produces the no-newline marker correctly; normalize only its directory headers.
diff = subprocess.run(['git', 'diff', '--no-index', '--src-prefix=a/', '--dst-prefix=b/', '--', 'before', 'after'],
                      cwd=SCRATCH, capture_output=True)
assert diff.returncode == 1 and diff.stdout and not diff.stderr
lines = []
for line in diff.stdout.decode('utf-8').splitlines(keepends=True):
    if line.startswith(('diff --git ', '--- ', '+++ ')):
        line = line.replace('a/before/', 'a/').replace('b/after/', 'b/')
    lines.append(line)
patch_path = RUN / 'candidate/candidate.patch'
patch_path.write_bytes(''.join(lines).encode('utf-8'))
paths = parse_patch_paths(patch_path.read_bytes().decode('utf-8'))
assert len(paths) == 3 and set(paths) == set(manifest['allowed_files'] + manifest['allowed_test_files'])
source = manifest['allowed_files'][0]
suite = manifest['required_tests'][0]
golden = manifest['reviewed_assertions'][0]['path']
intents = {
    source: ('Use right-to-left full-delimiter searches for negative counts while retaining the positive split behavior, insufficient-occurrence result and string type.', ['negative_overlap', 'unchanged_semantics']),
    suite: ('Insert the reviewed id=11 row and eight exact SQL/tag assertions before existing table cleanup; only statement-local fold/cache hints are used.', ['negative_overlap', 'fold_execute_column', 'unchanged_semantics']),
    golden: ('Insert the exact eight reviewed golden sections before existing sections, retaining null and one-empty-string rows and avoiding a new blank EOF.', ['negative_overlap', 'fold_execute_column', 'unchanged_semantics'])}
semantics = [
    {'id': 'negative_overlap', 'kind': 'boundary', 'description': 'Negative delimiter counts search from the right with non-overlapping occurrences, including aaa/aa and baaab/aa suffix boundaries.'},
    {'id': 'fold_execute_column', 'kind': 'regression', 'description': 'Approved folding-enabled, folding-disabled and real table-column assertions must each return their exact reviewed value.'},
    {'id': 'unchanged_semantics', 'kind': 'invariant', 'description': 'Preserve positive count, ordinary separator, insufficient occurrences, NULL handling, original tests and session/table cleanup contracts.'}]
dump(RUN / 'candidate/patch-proposal-input.json', {
    'decision': 'propose_patch',
    'root_cause': 'The baseline FE substringIndex splits the input from the left for both positive and negative counts. With a self-overlapping delimiter, that selects different occurrences than searching from the right: aaa split by aa leaves a, while the reviewed negative-count behavior selects the delimiter at index 1 and leaves an empty suffix. Handle negative counts using a bounded reverse search and widen before negation, without changing the BE implementation.',
    'evidence_refs': [str(RUN / 'evidence.yaml'), str(RUN / 'localization-review/approved-review.json'), source, suite],
    'source_policy': {'historical_fix_used': False, 'prior_run_candidate_used': False},
    'modifications': [{'path': path, 'intent': intents[path][0], 'semantic_refs': intents[path][1]} for path in paths],
    'semantic_change': {
        'before': 'Literal FE folding scans delimiter occurrences from the left and can disagree with the right-side BE/column result for negative counts and overlapping delimiters.',
        'after': 'The new Candidate searches from the right for negative counts and implements all eight approved literal SQL/golden assertions; results have not been executed.',
        'invariants': ['Only the one approved FE file, suite and golden are modified in the Candidate.',
                       'Existing positive-count semantics, insufficient matches and result type are preserved; NULL follows existing propagation.',
                       'Original test assertions and cleanup remain, with no session setting changes.',
                       'Golden rows are approved expected values, not captured execution evidence.']},
    'semantic_items': semantics,
    'test_coverage': [{'semantic_ref': item['id'], 'tests': manifest['required_tests'],
        'rationale': item['description'] + ' Mapped to the exact reviewed eight tags, with runtime coverage still unverified.'} for item in semantics],
    'expected_tests': manifest['required_tests'], 'blockers': []})
env = dict(os.environ)
env['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
env['PYTHONPATH'] = str(CONTROL)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
args = ['make', '--workspace', str(WORKSPACE), 'candidate-cycle', f'RUN_ID={RUN_ID}',
        f'CIRRODATA_REPO={REPO}', f'BASE_REF={prepared["repository"]["head"]}', 'CANDIDATE_CYCLE_ACTION=finalize']
with (OUT / '04-finalize.log').open('x') as stream:
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args], cwd=CONTROL,
                            env=env, stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0, 'finalizer failed; preserve log and use state-machine decision'
decision = load(RUN / 'agent-patch-loop/attempts/attempt-01-decision.json')
proposal = load(RUN / 'patch-proposal/patch-proposal.json')
quality_path = RUN / 'candidate-quality/candidate-quality-report.json'
quality = load(quality_path) if quality_path.is_file() else None
assert sha(manifest_path) == prepared['manifest_sha256']
assert all(sha(Path(path)) == value for path, value in prepared['parent_hashes'].items())
assert all(sha(Path(path)) == value for path, value in old.items())
assert control_plane_state(CONTROL) == prepared['control'] and repository_state(REPO) == prepared['repository']
report = {'run_id': RUN_ID, 'status': decision['status'], 'proposal_status': proposal['status'],
    'quality_status': quality['status'] if quality else 'not_run_blocked_proposal', 'next_action': decision['next_action'],
    'patch_paths': paths, 'patch_sha256': sha(patch_path), 'manifest_sha256': sha(manifest_path),
    'attempt_number': decision['candidate_generation']['attempt']['attempt_number'],
    'repairs_used': decision['candidate_generation']['attempt']['repairs_used'],
    'blockers': decision['candidate_generation']['attempt']['quality_blockers'],
    'control': prepared['control'], 'repository': prepared['repository'],
    'prior_files_preserved': len(old), 'prior_candidate_used_as_input': False,
    'parent_hashes_unchanged': True, 'target_unchanged': True, 'executor_approved': False,
    'runtime_executed': False, 'held_out_claim': False, 'command': args}
dump(OUT / 'candidate-report.json', report)
shutil.copy2(Path(__file__), OUT / 'candidate-operator.py')
print(json.dumps({key: report[key] for key in ('run_id', 'status', 'proposal_status', 'quality_status', 'repairs_used', 'blockers')}, indent=2))
