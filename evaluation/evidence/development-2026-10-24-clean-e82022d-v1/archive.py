from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
out = root / 'evaluation/evidence/development-2026-10-24-clean-e82022d-v1'
commit = 'e82022d0a161a0eb28d89b61c0820973e6103158'
assert not out.exists()
assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip() == commit
assert subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain']) == b''
report = json.loads((base / 'formal-report.json').read_text())
assert report['consumer_commit'] == commit and report['consumer_source_dirty'] is False
assert report['fresh_bound_index_generated'] and report['old_evidence_and_first_results_unchanged']
assert all(row['equal'] for row in report['normalized_investigation_matches_development_v2'].values())
tests = (base / 'clean-545-tests.log').read_text()
assert 'Ran 545 tests' in tests and '\nOK\n' in tests and '\nFAILED' not in tests
gates = (base / 'clean-gates.log').read_text()
markers = ('Localization non-regression gate passed', 'Index ranking benchmark: passed',
    'Controlled clue comparison: passed', 'Localization debt gate valid',
    'Post-release documentation and tag state are consistent.', 'Script version inventory valid: 48 scripts',
    'Skill product valid: 5 skills')
assert all(marker in gates for marker in markers)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
tracked = set(subprocess.check_output(['git', '-C', str(root), 'ls-files'], text=True).splitlines())
for relative, digest in report['old_evidence_hashes'].items():
    assert relative in tracked and sha(root / relative) == digest
out.mkdir()
def copy(source, relative):
    destination = out / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
for path in sorted(base.iterdir()):
    if path.is_file():
        copy(path, path.name)
for section in ('inputs', 'runs'):
    for path in sorted((base / 'replay' / section).rglob('*')):
        if path.is_file():
            copy(path, 'replay/' + section + '/' + path.relative_to(base / 'replay' / section).as_posix())
copy(base / 'replay/repo-index/summary.json', 'replay/repo-index/summary.json')
for name in ('localization-non-regression.json', 'index-ranking-current.json', 'clue-impact-current.json'):
    copy(root / '.generated/evaluation' / name, 'engineering/' + name)
manifest = {'status': 'clean_commit_diagnostic_recheck_passed', 'consumer_commit': commit, 'source_dirty': False,
    'formal_report': 'formal-report.json', 'formal_report_sha256': sha(out / 'formal-report.json'),
    'tests_passed': 545, 'cohort_non_regression_cases': 9, 'controlled_index_cases': 4,
    'clue_families': 2, 'clue_observations': 8, 'all_engineering_gates_passed': True,
    'fresh_index': True, 'same_frozen_inputs_and_query': True, 'old_development_evidence_preserved': True,
    'cases': 2, 'branches_replayed': ['branch-4.1'], 'full_manifest_predictions': 0,
    'bound_expected_blockers': 2, 'blocker_code': 'BRANCH_MAPPING_PENDING',
    'investigation_payloads_match_v2_excluding_run_id_and_contract_hash': True,
    'runtime_execution': 'not_performed', 'candidate_generated': False, 'edit_authority_granted': False,
    'held_out_acceptance': 'not_evaluated', 'localization_acceptance': 'not_passed',
    'multi_python_ci': 'not_run', 'pushed': False,
    'claim': 'Commit-bound review-only SQL projection/retrieval and blocking non-regression, not a localization/Manifest, runtime or held-out pass.'}
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
members = sorted(p for p in out.rglob('*') if p.is_file())
(out / 'SHA256SUMS').write_text(''.join(sha(p) + '  ' + p.relative_to(out).as_posix() + '\n' for p in members))
print(json.dumps({'archive': str(out), 'members': len(members), 'consumer_commit': commit}, indent=2))
