from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
COMMIT = '99a172c19acdb22f2e1f045be91a5b953e9ba1d2'
DESTINATION = ROOT / 'evaluation/evidence/0.16.0/context-trimming-clean-99a172c-v1'
STAGING = ROOT / '.generated/context-trimming-clean-99a172c-v1-staging'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text())

def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()

assert git(CONTROL, 'rev-parse', 'HEAD') == COMMIT
assert not git(CONTROL, 'status', '--porcelain=v1')
tracked = set(subprocess.check_output(['git', '-C', str(CONTROL), 'ls-files', '-z']).decode().split('\0'))
inventories = sorted((CONTROL / 'evaluation/evidence/0.16.0').glob('*/SHA256SUMS'))
members = 0
for inventory in inventories:
    for line in inventory.read_text().splitlines():
        value, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert sha(path) == value and path.relative_to(CONTROL).as_posix() in tracked
        members += 1
assert len(inventories) == 25
for name in ('clean-gates.log', 'clean-wrapper-tests.log'):
    content = (BASE / name).read_text()
    assert 'Ran 515 tests' in content and '\nOK\n' in content and '\nFAILED (' not in content
ci = read(BASE / 'ci-status.json')
assert ci['headSha'] == COMMIT and ci['conclusion'] == 'success'
assert all(job['conclusion'] == 'success' for job in ci['jobs'])
assert {f'test ({version})' for version in ('3.10', '3.11', '3.12', '3.13', '3.14')} <= {job['name'] for job in ci['jobs']}
current = read(BASE / 'clue-comparison.json')
reference = read(CONTROL / 'evaluation/evidence/0.16.0/context-trimming-development-v1/after-saturation.json')
wrapper = read(BASE / 'wrapper/evaluation/clue-impact-current.json')
for report in (current, wrapper):
    assert report['status'] == 'passed' and report['control_commit'] == COMMIT
    assert report['evaluator_commit_bound'] and not report['control_source_dirty']
    for key in ('dataset_sha256', 'labels_sha256', 'evaluator_sha256', 'producer_files_sha256', 'predictions_sha256', 'budget', 'metrics'):
        assert report[key] == reference[key], key
cohort = read(BASE / 'cohort.json')
old = read(CONTROL / 'evaluation/evidence/0.16.0/context-trimming-development-v1/cohort-after-v3.json')
assert cohort['status'] == 'passed' and cohort['worktree_unchanged'] and len(cohort['cases']) == 9
assert cohort['control_plane']['worktree_clean']
case_comparison = []
keys = ('case_id', 'allowed_files', 'required_tests', 'manifest_mode', 'manifest_decision', 'blocked_reasons', 'lineage_status', 'contract_status')
for fresh, previous in zip(cohort['cases'], old['cases']):
    assert {key: fresh[key] for key in keys} == {key: previous[key] for key in keys}
    case_comparison.append({key: fresh[key] for key in keys})
source = read(BASE / 'source-selection-structured/report.json')
assert source['control_commit'] == COMMIT and source['control_clean_before_after']
assert source['core_selection_comparison_passed'] and len(source['cases']) == 6
assert source['source_and_frozen_inputs_unchanged']
def reason_lists(reason):
    result = []
    for part in reason.split(' | '):
        content = re.fullmatch(r'Exact identifier overlap: ([a-z0-9_, ]+) \(file content\)', part)
        symbols = re.fullmatch(r'semantic symbol term:([a-z0-9_,]+)', part)
        if content:
            part = 'Exact identifier overlap: ' + ','.join(sorted(name.strip() for name in content.group(1).split(','))) + ' (file content)'
        elif symbols:
            part = 'semantic symbol term:' + ','.join(sorted(symbols.group(1).split(',')))
        result.append(part)
    return ' | '.join(result)
reason_changes = []
for case in source['cases']:
    for previous, fresh in zip(case['runs']['before']['rankings'], case['runs']['after']['rankings']):
        if previous['reason'] != fresh['reason']:
            reason_changes.append({'branch': case['branch'], 'family': case['family'], 'path': fresh['path'],
                                   'only_list_order_differs': reason_lists(previous['reason']) == reason_lists(fresh['reason'])})
reason_order_only = all(item['only_list_order_differs'] for item in reason_changes)
assert 'AssertionError' in (BASE / 'source-recheck.log').read_text()
assert 'AssertionError' in (BASE / 'source-reviewed.log').read_text()
for seed in (0, 1):
    row = read(BASE / f'source-selection-seed-{seed}/branch-3.1-be-row.json')
    assert [{key: value for key, value in item.items() if key != 'reason'} for item in row['runs']['before']['rankings']] == [
        {key: value for key, value in item.items() if key != 'reason'} for item in row['runs']['after']['rankings']]
assert not DESTINATION.exists() and not STAGING.exists()
STAGING.mkdir(parents=True)

def copy(path, relative):
    target = STAGING / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)

for name in ('clean-gates.log', 'clean-wrapper-tests.log', 'clean-wrapper-clues.log', 'ci-status.json',
             'clue-comparison.json', 'cohort.json', 'cohort-evaluation.json', 'cohort.log',
             'source_recheck.py', 'source-recheck.log', 'source_recheck_diagnostic.py', 'source-diagnostic.log',
             'source_recheck_seed.py', 'source-seed-0.log', 'source-seed-1.log',
             'source_recheck_reviewed.py', 'source-reviewed.log', 'source_recheck_structured.py', 'source-structured.log'):
    copy(BASE / name, name)
for name in ('source-selection-diagnostic', 'source-selection-seed-0', 'source-selection-seed-1', 'source-selection-structured'):
    shutil.copytree(BASE / name, STAGING / name)
copy(BASE / 'wrapper/evaluation/clue-impact-current.json', 'wrapper-clue-comparison.json')
for child in (BASE / 'cohort').iterdir():
    if child.name == 'repo-index':
        continue
    if child.is_dir():
        shutil.copytree(child, STAGING / 'cohort' / child.name)
    elif child.is_file():
        copy(child, Path('cohort') / child.name)
index_hashes = {path.name: sha(path) for path in (BASE / 'cohort/repo-index').iterdir() if path.is_file()}
(STAGING / 'cohort-comparison.json').write_text(json.dumps(case_comparison, indent=2) + '\n')
(STAGING / 'explanation-order-finding.json').write_text(json.dumps({'changes': reason_changes,
    'all_observed_changes_are_list_order_only': reason_order_only,
    'raw_reports_not_normalized_or_replaced': True}, indent=2) + '\n')
(STAGING / 'archive-inventory-proof.json').write_text(json.dumps({'control_commit': COMMIT, 'inventories': len(inventories),
    'members_present_hash_matched_and_git_tracked': members}, indent=2) + '\n')
producer_paths = ('scripts/context_pack.py', 'scripts/apply_patch_plan.py', 'scripts/routing_identifiers.py',
                  'scripts/localization_rules.py', 'knowledge-map/localization-rules.yaml', 'schemas/context-pack.schema.json',
                  'Makefile', 'tests/test_context_relevance_trimming.py', 'tests/test_clue_impact_evaluation.py')
producer_hashes = {name: sha(CONTROL / name) for name in producer_paths}
assert all(sha(ROOT / name) == value for name, value in producer_hashes.items())
manifest = {'authoritative': False, 'purpose': 'committed_clean_context_trimming_consumer_recheck',
    'control_commit': COMMIT, 'control_clean_before_after': True, 'producer_files_sha256': producer_hashes,
    'ci_url': ci['url'], 'ci_status': 'success', 'unit_tests_each_entry': 515,
    'python_ci_versions': ['3.10', '3.11', '3.12', '3.13', '3.14'], 'ci_package_job_passed': True,
    'inventories_verified': len(inventories), 'inventory_members_verified': members,
    'controlled_clue_prediction_bytes_match_frozen_development': True,
    'nine_case_scope_tests_blocker_and_lineage_match_development': True, 'cohort_index_sha256': index_hashes,
    'three_branch_six_attempt_structured_source_selection_match_development': True,
    'strict_source_explanation_byte_equality': 'failed_and_preserved',
    'narrow_identifier_order_normalization': 'insufficient_and_failed_attempt_preserved',
    'source_explanation_comparison_excluded_from_structured_equivalence': True,
    'raw_source_predictions_preserved_without_normalization': True,
    'all_observed_explanation_differences_are_list_order_only': reason_order_only,
    'finding': 'Unordered sets produce different ordering in human-readable exact-identifier and semantic-symbol lists across processes. Typed candidate order, score, source, source blobs/hashes, include metadata and budgets are checked separately. Raw explanation byte equality remains failed; no product fix is made in this audit-only batch.',
    'doris_source_or_service_mutations': False, 'runtime_execution': False,
    'old_runtime_control_commit_not_rebound': True, 'first_issue_predictions_not_overwritten': True,
    'independent_held_out': False, 'version_bump': False, 'release_authorized': False,
    'not_claimed': ['Byte-identical source explanation replay', 'Real-query context precision convergence',
                    'New branch-wide or held-out qualification', 'Fresh compile/regression success from static replay']}
(STAGING / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
copy(Path(__file__), 'archive_clean_review.py')
(STAGING / 'SHA256SUMS').write_text(''.join(sha(path) + '  ' + path.relative_to(STAGING).as_posix() + '\n'
    for path in sorted(STAGING.rglob('*')) if path.is_file()))
os.replace(STAGING, DESTINATION)
assert not git(CONTROL, 'status', '--porcelain=v1')
print(json.dumps({'archive': str(DESTINATION), 'verified_inventories': len(inventories), 'verified_members': members}, indent=2))
