from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
REPLAY = BASE / 'reviewed-final-replay'
OUTPUT = ROOT / 'evaluation/evidence/0.16.0/admission-review-development-v1'
assert not OUTPUT.exists()
assert subprocess.check_output(['git', '-C', str(ROOT), 'diff', '--name-only', '--', 'evaluation/evidence']) == b''
report = json.loads((REPLAY / 'replay-report.json').read_text())
assert report['problem_families'] == 2 and report['denominator_and_first_outcomes_unchanged']
for name, digest in report['source_files_sha256'].items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
logs = ('/private/tmp/v016-p1-reviewed-final-gates.log', '/private/tmp/v016-p1-reviewed-final-wrapped.log')
for name in logs:
    value = Path(name).read_text()
    assert 'Ran 495 tests' in value and '\nOK\n' in value and 'FAILED (failures=' not in value
OUTPUT.mkdir()
shutil.copytree(REPLAY, OUTPUT / 'consumer-replay')
for name in logs:
    shutil.copy2(name, OUTPUT / Path(name).name)
shutil.copy2(BASE / 'replay_p1.py', OUTPUT / 'replay_p1.py')
shutil.copy2(Path(__file__), OUTPUT / Path(__file__).name)
files = report['source_files_sha256'].copy()
files['tests/test_evaluation_registry.py'] = hashlib.sha256((ROOT / 'tests/test_evaluation_registry.py').read_bytes()).hexdigest()
manifest = {
    'authoritative': False, 'purpose': 'original_0.16_P1_append_only_admission_review_development',
    'source_dirty': True, 'control_base_commit': report['control_base_commit'], 'source_files_sha256': files,
    'canonical_tests_passed': 495, 'wrapped_tests_passed': 495, 'skill_count': 5, 'script_count': 48,
    'localization_non_regression_cases': 9, 'controlled_index_cases': 4, 'localization_debt_gate': 'passed',
    'real_archived_problem_families_consumed': 2, 'appended_reviews': 4,
    'original_input_and_first_result_unchanged': True, 'prior_archives_unchanged': True,
    'held_out_acceptance': 'not_evaluated', 'new_human_eligibility_approval': False,
    'runtime_execution': False, 'doris_worktree_accessed_or_modified': False,
    'automatic_mutation_authorized': False, 'version_bump': False, 'release': False,
    'notes': ['Original P1 was implemented, not deferred or silently removed.',
              'Known public exclusions are consumed from original frozen evidence; exact-version runtime applicability remains unknown.',
              'These are dirty development results; clean-commit consumer acceptance remains pending.',
              'Old FE/BE runtime evidence retains its own earlier clean control commit.']
}
(OUTPUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
(OUTPUT / 'SHA256SUMS').write_text(''.join(
    hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(OUTPUT).as_posix() + '\n'
    for path in sorted(OUTPUT.rglob('*')) if path.is_file()
))
subprocess.run(['git', '-C', str(ROOT), 'diff', '--check'], check=True)
print(OUTPUT)
