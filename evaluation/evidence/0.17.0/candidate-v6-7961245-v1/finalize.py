from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
WORKSPACE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay')
RUN_ID = 'development-68716-41-v6'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = WORKSPACE.parent / 'doris41'
OUT = BASE / 'evidence'
SCRATCH = OUT / 'scratch'
sys.path.insert(0, str(CONTROL))
from scripts.patch_executor import parse_patch_paths
from scripts.replay_localization_cohort import control_plane_state, repository_state


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


prepared = load(OUT / 'prepare-report.json')
assert control_plane_state(CONTROL) == prepared['control']
assert repository_state(REPO) == prepared['repository']
manifest_path = RUN / 'patch-apply/patch-edit-manifest.json'
manifest = load(manifest_path)
assert sha(manifest_path) == prepared['manifest_sha256']
patch = RUN / 'candidate/candidate.patch'
draft = RUN / 'candidate/patch-proposal-input.json'
assert not patch.exists() and not draft.exists()
diff = subprocess.run(['git', 'diff', '--no-index', '--src-prefix=a/', '--dst-prefix=b/', '--', 'before', 'after'],
                      cwd=SCRATCH, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
assert diff.returncode == 1 and diff.stdout and not diff.stderr
lines = []
for line in diff.stdout.decode().splitlines(keepends=True):
    if line.startswith(('diff --git ', '--- ', '+++ ')):
        line = line.replace('a/before/', 'a/').replace('b/after/', 'b/')
    lines.append(line)
with patch.open('xb') as stream:
    stream.write(''.join(lines).encode())
paths = parse_patch_paths(patch.read_bytes().decode())
assert len(paths) == 3 and set(paths) == set(manifest['allowed_files'] + manifest['allowed_test_files'])
source = manifest['allowed_files'][0]
suite = manifest['required_tests'][0]
golden = manifest['reviewed_assertions'][0]['path']
before = (SCRATCH / 'before' / golden).read_bytes()
after = (SCRATCH / 'after' / golden).read_bytes()
start = after.index(b'-- !review_fold_rightmost --')
end = after.index(b'-- !sql --', start)
assert after[:start] + after[end:] == before
source_after = (SCRATCH / 'after' / source).read_bytes()
source_before = (SCRATCH / 'before' / source).read_bytes()
method_begin = b'    public static Expression substringIndex('
method_end = b'    /**\n     * Executable arithmetic functions strcmp'
assert source_after[:source_after.index(method_begin)] == source_before[:source_before.index(method_begin)]
assert source_after[source_after.index(method_end):] == source_before[source_before.index(method_end):]
semantics = [
    {'id': 'rightmost_delimiter', 'kind': 'boundary', 'description': 'For negative counts choose non-overlapping full delimiters from right to left, including overlapping source patterns and counts beyond available occurrences.'},
    {'id': 'reviewed_result_consistency', 'kind': 'regression', 'description': 'Each approved folding-enabled, folding-disabled and table-column query must assert its exact reviewed result, including the one-empty-string row.'},
    {'id': 'preserve_existing_contract', 'kind': 'invariant', 'description': 'Preserve positive counts, NULL propagation, StringLike result types, existing suite results, local statement hints and table cleanup; consume golden blocks in suite call order.'},
]
intents = {
    source: ('Handle negative counts in substringIndex with lastIndexOf starting at the rightmost possible delimiter; move left by the complete delimiter width and widen the negated count. Preserve positive split semantics and return the original literal when matches run out.', ['rightmost_delimiter', 'preserve_existing_contract']),
    suite: ('Before the third existing qt_sql, insert id=11 and the eight exact reviewed literal SQL/tag assertions; delete only id=11 before the original query so its result stays unchanged. Keep statement hints local and existing cleanup intact.', ['reviewed_result_consistency', 'preserve_existing_contract']),
    golden: ('Place the eight exact reviewed expected blocks between the second and third original sql blocks, matching call order. Preserve old rows and original EOF bytes, including exact empty-string and NULL encodings; these are expectations, not observed outputs.', ['rightmost_delimiter', 'reviewed_result_consistency', 'preserve_existing_contract']),
}
save(draft, {
    'decision': 'propose_patch',
    'root_cause': 'StringArithmetic.substringIndex on the exact baseline always splits from the left before selecting a suffix for negative counts. A self-overlapping delimiter therefore chooses a different occurrence than right-to-left evaluation: aaa/aa/-1 folds to a instead of the reviewed empty suffix. Select negative-count occurrences from the right in this FE method without changing BE or expanding the approved scope.',
    'evidence_refs': [str(RUN / 'evidence.yaml'), str(RUN / 'localization-review/approved-review.json'), source, suite],
    'source_policy': {'historical_fix_used': False, 'prior_run_candidate_used': False},
    'modifications': [{'path': path, 'intent': intents[path][0], 'semantic_refs': intents[path][1]} for path in paths],
    'semantic_change': {'before': 'Negative-count FE folding selects from a left-to-right split, which can disagree with the reviewed rightmost occurrence behavior.',
        'after': 'The Candidate searches full delimiter occurrences from the right for negative counts and authors the exact eight approved assertions in a forward-reachable golden layout; no SQL has been executed.',
        'invariants': ['Only the exact approved FE method, existing suite and golden are changed.',
                       'Positive count splitting, insufficient-occurrence input result, NULL handling and literal type are preserved.',
                       'The temporary id=11 row is removed before the existing final query; original golden output and cleanup are preserved.',
                       'Expected golden rows and static quality approval do not imply compilation or fail-before/pass-after success.']},
    'semantic_items': semantics,
    'test_coverage': [{'semantic_ref': item['id'], 'tests': manifest['required_tests'],
                       'rationale': item['description'] + ' Bound to the eight approved assertion plans; runtime coverage is not verified.'}
                      for item in semantics],
    'expected_tests': manifest['required_tests'], 'blockers': []})
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(CONTROL), PYTHONPATH=str(CONTROL))
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
command = ['make', '--workspace', str(WORKSPACE), 'candidate-cycle', f'RUN_ID={RUN_ID}',
           f'CIRRODATA_REPO={REPO}', f'BASE_REF={prepared["repository"]["head"]}', 'CANDIDATE_CYCLE_ACTION=finalize']
with (OUT / '02-finalize.log').open('x') as stream:
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *command],
                            cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0, 'inspect preserved finalization log; do not bypass cycle state'
decision = load(RUN / 'agent-patch-loop/attempts/attempt-01-decision.json')
proposal = load(RUN / 'patch-proposal/patch-proposal.json')
quality_path = RUN / 'candidate-quality/candidate-quality-report.json'
quality = load(quality_path) if quality_path.is_file() else None
assert all(sha(Path(path)) == value for path, value in prepared['protected_parent_hashes'].items())
assert all(sha(Path(path)) == value for path, value in prepared['old_frozen_evidence'].items())
assert control_plane_state(CONTROL) == prepared['control'] and repository_state(REPO) == prepared['repository']
save(OUT / 'candidate-report.json', {'run_id': RUN_ID, 'status': decision['status'],
    'proposal_status': proposal['status'], 'quality_status': quality['status'] if quality else 'not_run',
    'attempt_number': decision['candidate_generation']['attempt']['attempt_number'],
    'repairs_used': decision['candidate_generation']['attempt']['repairs_used'],
    'next_action': decision['next_action'], 'blockers': decision['candidate_generation']['attempt']['quality_blockers'],
    'manifest_sha256': sha(manifest_path), 'patch_sha256': sha(patch), 'patch_paths': paths,
    'control': prepared['control'], 'repository': prepared['repository'],
    'old_evidence_preserved': True, 'approved_parents_unchanged': True,
    'old_golden_blocks_and_eof_unchanged': True, 'java_changes_within_approved_method_only': True,
    'executor_approved': False, 'runtime_executed': False, 'command': command})
print(json.dumps({key: load(OUT / 'candidate-report.json')[key]
    for key in ('status', 'proposal_status', 'quality_status', 'attempt_number', 'repairs_used', 'blockers')}, indent=2))
