from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
OUTPUT = ROOT / 'evaluation/evidence/0.16.0/clue-impact-development-v1'
assert not OUTPUT.exists()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
expected = subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD'], text=True).strip()
assert expected.startswith('e1548d5')
assert subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain=v1']) == b''
members = 0
inventories = sorted((CONTROL / 'evaluation/evidence/0.16.0').glob('*/SHA256SUMS'))
for inventory in inventories:
    for line in inventory.read_text().splitlines():
        digest, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert path.is_file() and sha(path) == digest
        subprocess.run(['git', '-C', str(CONTROL), 'ls-files', '--error-unmatch', '--', str(path.relative_to(CONTROL))],
                       check=True, stdout=subprocess.DEVNULL)
        members += 1
assert len(inventories) == 22 and members == 1237
comparison = json.loads((BASE / 'comparison-v3-on-clean-ranker.json').read_text())
current = json.loads((ROOT / '.generated/evaluation/clue-impact-current.json').read_text())
assert comparison['status'] == current['status'] == 'passed'
assert comparison['control_source_dirty'] is False and comparison['evaluator_commit_bound'] is False
assert comparison['predictions_sha256'] == current['predictions_sha256']
assert comparison['evaluator_sha256'] == sha(ROOT / 'evaluation/clue-impact-v1/evaluate.py')
for name, value in comparison['producer_files_sha256'].items():
    assert sha(CONTROL / name) == sha(ROOT / name) == value
for name in ('full-development-gates.log', 'wrapped-tests.log'):
    log = (BASE / name).read_text()
    assert 'Ran 504 tests' in log and '\nOK\n' in log
first = json.loads((BASE / 'initial-comparison.json').read_text())
assert first['status'] == 'failed'
assert first['dataset_sha256'] == sha(BASE / 'initial-dataset.yaml')
assert first['labels_sha256'] == sha(BASE / 'initial-labels.yaml')
OUTPUT.mkdir()
for name in ('initial-comparison.json', 'initial-dataset.yaml', 'initial-labels.yaml', 'comparison-v2.json',
             'comparison-v3-on-clean-ranker.json', 'clean-archive-proof.log', 'targeted-tests.log',
             'full-development-gates.log', 'wrapped-tests.log'):
    shutil.copy2(BASE / name, OUTPUT / name)
shutil.copy2(ROOT / '.generated/evaluation/clue-impact-current.json', OUTPUT / 'comparison-on-development-control.json')
snapshots = [
    'evaluation/clue-impact-v1/evaluate.py', 'evaluation/clue-impact-v1/dataset.yaml',
    'evaluation/clue-impact-v1/labels.yaml', 'tests/test_clue_impact_evaluation.py',
    'Makefile', '.github/workflows/ci.yml',
]
for relative in snapshots:
    path = OUTPUT / 'reviewed-files' / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / relative, path)
manifest = {
    'authoritative': False, 'purpose': 'controlled_four_clue_comparison_development_and_clean_archive_recheck',
    'control_commit': expected, 'clean_ranker_control_before_after': True,
    'evaluation_driver_commit_bound': False, 'primary_source_dirty': True,
    'clean_archives': {'inventories': 22, 'members_present_hash_matched_and_git_tracked': 1237,
                       'six_omitted_original_members_repaired': True},
    'producer_files_sha256': comparison['producer_files_sha256'],
    'reviewed_files_sha256': {relative: sha(ROOT / relative) for relative in snapshots},
    'unit_tests_each_entry': 504, 'controlled_families': 2, 'primary_observations': 8, 'counterexamples': 2,
    'unchanged_production_ranker': True, 'context_budget_unchanged': comparison['budget'],
    'labels_loaded_after_all_predictions': True, 'old_failure_preserved': True,
    'old_failure_driver_source_not_fully_frozen': True,
    'remaining_context_noise_reported': True, 'manifest_authorization_evaluated': False,
    'first_real_issue_predictions_changed': False, 'independent_held_out': False,
    'fresh_runtime_execution': False, 'version_bump': False, 'release_authorized': False,
    'notes': ['Clean ranker provenance is not a clean-commit claim for the new uncommitted evaluator.',
              'Initial evaluation wrongly required adding a header already selected; final assertions retain no-duplicate control.',
              'The revised controlled layout explicitly tests header insertion and preserves both earlier reports.',
              'Owner-first checks do not imply context precision convergence; 9-10 irrelevant contexts remain.',
              'All evaluation labels/assets are source-only; never Candidate input.'],
}
(OUTPUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
shutil.copy2(Path(__file__), OUTPUT / Path(__file__).name)
(OUTPUT / 'SHA256SUMS').write_text(''.join(sha(path) + '  ' + path.relative_to(OUTPUT).as_posix() + '\n'
                                         for path in sorted(OUTPUT.rglob('*')) if path.is_file()))
print(OUTPUT)
