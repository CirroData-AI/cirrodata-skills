from pathlib import Path
import ast
import hashlib
import json
import os
import shutil
import subprocess

BASE = Path(__file__).resolve().parent
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
CLEAN = BASE / 'control'
OLD_DEV = BASE / 'development-control'
MID = BASE / 'development-control-v2'
DEV = BASE / 'development-control-v3'
COMMIT = '691e35b888427cf12c70692521d5f8e558b65552'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text())

def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()

def decision_ast(root):
    function = next(node for node in ast.parse((root / 'scripts/context_pack.py').read_text()).body
                    if isinstance(node, ast.FunctionDef) and node.name == 'select_candidate_files')
    function.body = [node for node in function.body if not (
        isinstance(node, ast.If) and ast.unparse(node.test) == 'selection_diagnostics is not None')]
    return ast.dump(function, include_attributes=False)

assert decision_ast(OLD_DEV) == decision_ast(MID)
assert decision_ast(DEV) == decision_ast(ROOT)
assert git(CLEAN, 'rev-parse', 'HEAD') == COMMIT and not git(CLEAN, 'status', '--porcelain=v1')
members = 0
inventories = sorted((CLEAN / 'evaluation/evidence/0.16.0').glob('*/SHA256SUMS'))
for inventory in inventories:
    for line in inventory.read_text().splitlines():
        value, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert sha(path) == value
        subprocess.run(['git', '-C', str(CLEAN), 'ls-files', '--error-unmatch', '--', str(path.relative_to(CLEAN))],
                       check=True, stdout=subprocess.DEVNULL)
        members += 1
assert len(inventories) == 23 and members == 1255
baseline = read(BASE / 'baseline.json')
current = read(BASE / 'after-saturation.json')
assert baseline['status'] == current['status'] == 'passed'
assert baseline['evaluator_commit_bound'] and not baseline['control_source_dirty']
assert current['control_source_dirty'] and not current['evaluator_commit_bound']
for key in ('dataset_sha256', 'labels_sha256', 'evaluator_sha256', 'budget'):
    assert baseline[key] == current[key]
before = read(BASE / 'cohort-before.json')
first = read(BASE / 'cohort-after.json')
compact = read(BASE / 'cohort-after-v2.json')
after = read(BASE / 'cohort-after-v3.json')
assert before['status'] == 'passed'
assert first['status'] == after['status'] == 'development_passed_uncommitted'
assert len(before['cases']) == len(after['cases']) == 9
assert before['worktree_unchanged'] and after['worktree_unchanged']
cohort = []
for b, f, a in zip(before['cases'], first['cases'], after['cases']):
    assert b['case_id'] == a['case_id'] == f['case_id']
    for key in ('allowed_files', 'required_tests', 'manifest_mode', 'manifest_decision', 'blocked_reasons', 'lineage_status', 'contract_status'):
        assert b[key] == a[key], (b['case_id'], key)
    packs = {label: read(BASE / directory / 'runs' / b['case_id'] / 'context-pack/context-pack.json')
             for label, directory in [('before', 'cohort-before'), ('first', 'cohort-after'),
                                      ('compact', 'cohort-after-v2'), ('after', 'cohort-after-v3')]}
    assert [i['path'] for i in packs['first']['context_files']] == [i['path'] for i in packs['compact']['context_files']]
    cohort.append({'case_id': b['case_id'], 'scope_tests_blockers_unchanged': True,
                   'files': {label: len(pack['context_files']) for label, pack in packs.items()},
                   'context_payload_bytes': {label: pack['context_budget']['used_total_bytes'] for label, pack in packs.items()},
                   'pack_json_bytes': {'before': b['context_bytes'], 'first': f['context_bytes'], 'after': a['context_bytes']},
                   'allowed_files': a['allowed_files'], 'required_tests': a['required_tests'],
                   'blocked_reasons': a['blocked_reasons']})
for name, count in [('clean-baseline-gates.log', 504), ('development-saturation-gates.log', 515), ('development-saturation-wrapper-tests.log', 515)]:
    content = (BASE / name).read_text()
    assert f'Ran {count} tests' in content and '\nOK\n' in content and '\nFAILED (' not in content
snapshots = ['scripts/context_pack.py', 'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md', 'schemas/context-pack.schema.json',
             'Makefile', 'skills/doris-context-pack/SKILL.md', 'tests/test_context_relevance_trimming.py', 'tests/test_clue_impact_evaluation.py']
for name in snapshots:
    assert sha(ROOT / name) == sha(DEV / name)
source = read(BASE / 'source-selection-final/report.json')
assert len(source['cases']) == 6 and source['source_and_frozen_inputs_unchanged']

def stage(name):
    destination = ROOT / 'evaluation/evidence/0.16.0' / name
    assert not destination.exists()
    staging = ROOT / '.generated' / (name + '-archive-staging')
    assert not staging.exists()
    staging.mkdir(parents=True)
    return staging, destination

def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

def finish(staging, destination, manifest):
    (staging / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    copy(Path(__file__), staging / 'archive_results.py')
    (staging / 'SHA256SUMS').write_text(''.join(sha(path) + '  ' + path.relative_to(staging).as_posix() + '\n'
        for path in sorted(staging.rglob('*')) if path.is_file()))
    os.replace(staging, destination)

def copy_replay(directory, staging):
    # Index bytes are reproducible from the bound Git tree; retain their hashes,
    # not the large generated index or evaluator labels in a Candidate bundle.
    for child in (BASE / directory).iterdir():
        if child.name == 'repo-index':
            continue
        if child.is_dir():
            shutil.copytree(child, staging / directory / child.name)
        elif child.is_file():
            copy(child, staging / directory / child.name)
    for suffix in ('.json', '-evaluation.json', '.log'):
        copy(BASE / (directory + suffix), staging / (directory + suffix))

s, d = stage('clue-impact-clean-691e35b-v1')
for name in ('baseline.json', 'clean-baseline-gates.log', 'clean-wrapper.log'):
    copy(BASE / name, s / name)
copy_replay('cohort-before', s)
finish(s, d, {'authoritative': False, 'purpose': 'clean_committed_clue_comparison_and_nine_case_repository_replay',
             'control_commit': COMMIT, 'control_clean_before_after': True, 'evaluator_commit_bound': True,
             'unit_tests': 504, 'inventories_verified': len(inventories), 'members_hash_matched_and_git_tracked': members,
             'cohort_cases': 9, 'cohort_metrics': read(BASE / 'cohort-before-evaluation.json')['metrics'],
             'wrapper_default_report_location_finding': 'Without a bound RUN_ID, default report fell back to the source checkout .generated directory; fixed only in the later development batch.',
             'runtime_execution': False, 'independent_held_out': False, 'version_bump': False, 'push': False})
s, d = stage('context-trimming-development-v1')
for name in ('after-initial.json', 'after.json', 'after-final-v2.json', 'after-compact.json',
             'initial-trimming-tests.log', 'trimming-targeted-tests.log', 'development-gates.log', 'development-gates-v2.log',
             'development-final-gates.log', 'development-final-gates-v2.log', 'development-compact-gates.log',
             'development-wrapper-tests.log', 'development-compact-wrapper-tests.log', 'corrected-wrapper.log',
             'development-saturation-gates.log', 'development-saturation-wrapper-tests.log', 'saturation-targeted.log',
             'old-saturation-counterexample.log', 'check_saturation_counterexample.py', 'after-saturation.json',
             'final-small-guards.log', 'final-small-guards-v2.log',
             'corrected-wrapper-compact.log',
             'final-targeted.log', 'source-selection.log', 'source_selection_comparison.py',
             'source-selection-final.log', 'source_selection_final.py'):
    copy(BASE / name, s / name)
copy(BASE / 'source-selection/report.json', s / 'source-selection/report.json')
copy(BASE / 'source-selection-final/report.json', s / 'source-selection-final/report.json')
copy(BASE / 'corrected-wrapper/evaluation/clue-impact-current.json', s / 'corrected-wrapper-report.json')
for name in snapshots:
    copy(ROOT / name, s / 'reviewed-files' / name)
for name in ('scripts/context_pack.py', 'schemas/context-pack.schema.json'):
    copy(OLD_DEV / name, s / 'first-trimming-files' / name)
    copy(MID / name, s / 'compact-trimming-files' / name)
copy(ROOT / 'skills/doris-context-pack/references/context-selection.md', s / 'reviewed-files/skills/doris-context-pack/references/context-selection.md')
copy_replay('cohort-after', s)
copy_replay('cohort-after-v2', s)
copy_replay('cohort-after-v3', s)
(s / 'cohort-comparison.json').write_text(json.dumps(cohort, indent=2) + '\n')
finish(s, d, {'authoritative': False, 'purpose': 'generic_context_trimming_development_comparison',
             'base_control_commit': COMMIT, 'source_dirty': True, 'new_code_committed': False,
             'reviewed_files_sha256': {name: sha(ROOT / name) for name in snapshots},
             'unit_tests_each_entry': 515, 'fixed_dataset_labels_and_evaluator_unchanged': True,
             'cohort_cases': 9, 'scope_tests_blockers_and_lineage_unchanged': True,
             'cohort_metrics': read(BASE / 'cohort-after-v3-evaluation.json')['metrics'],
             'first_trimming_large_audit_metadata_preserved': True,
             'final_audit_sample_max_files': 4, 'internal_selected_paths_not_duplicated_in_pack': True,
             'source_selection_branches': 3, 'source_selection_attempts': 6,
             'source_selection_ranker': 'final development snapshot; frozen before results reused with exact source/input/index hash checks',
             'source_selection_uses_reused_hashed_indexes': True,
             'source_selection_is_not_full_cross_branch_manifest_or_runner_validation': True,
             'wrapper_caller_owned_output_fixed': True,
             'preserved_failures': ['missing Skill producer version synchronization', 'nested Make output override leaked into a standalone caller test',
                                    'old pruner dropped a competing index reference under Manifest score saturation; final version retains it'],
             'real_issue_first_predictions_changed': False, 'historical_runtime_not_reexecuted': True,
             'runtime_execution': False, 'Doris_source_or_services_changed': False,
             'independent_held_out': False, 'version_bump': False, 'release_authorized': False,
             'limits': ['Controlled two-family precision improvement is not unknown-issue generalization.',
                        'Real development queries still consume all 11 slots; no broad context precision convergence claim.',
                        'Repository blocker accuracy remains 0.888889; compile/regression were not observed in this static replay.',
                        'New development source still needs a committed clean replay before release review.']})
print('Archived clean baseline and uncommitted trimming evidence.')
