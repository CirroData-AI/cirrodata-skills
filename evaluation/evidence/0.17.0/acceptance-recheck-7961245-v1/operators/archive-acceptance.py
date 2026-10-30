from pathlib import Path
import hashlib
import json
import shutil
import subprocess

BASE = Path(__file__).resolve().parent
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
CONTROL = Path('/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/control')
DEST = ROOT / 'evaluation/evidence/0.17.0/acceptance-recheck-7961245-v1'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

assert not DEST.exists()
engineering = json.loads((BASE / 'engineering/summary.json').read_bytes())
supplemental = json.loads((BASE / 'engineering/supplemental-summary.json').read_bytes())
assert engineering['status'] == 'passed' and supplemental['passed']
assert b'Ran 571 tests' in (BASE / 'engineering/01-tests.log').read_bytes()
comparison = json.loads((BASE / 'repository-rechecks/nine-case-comparison.json').read_bytes())
assert comparison['status'] == 'passed' and not comparison['errors']
selection = json.loads((BASE / 'repository-rechecks/selection-differences-review.json').read_bytes())
assert len(selection['rows']) == 6 and all(x['core_selection_equal'] and x['companion_equal'] and x['budget_equal'] for x in selection['rows'])
cross = json.loads((BASE / 'cross-branch-manifests-v2/scope-set-review.json').read_bytes())
assert cross['status'] == 'passed' and len(cross['rows']) == 4
approval = json.loads((BASE / 'acceptance-amendment-approval.json').read_bytes())
assert approval['verbatim_answer'] == '批准该口径修订，保留阻断案例'
assert approval['assessment_sha256'] == sha(BASE / '69490-baseline/review-assessment.json')
assert subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain']) == b''
assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD'], text=True).strip() == '79612456e8dd097270649daff3d0ff7497c24dbe'
old_count = 0
for inventory in sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS')):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(inventory.parent / relative) == expected
        old_count += 1
DEST.mkdir()
mapping = {}

def copy(path, relative):
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    mapping[relative] = {'original_path': str(path), 'sha256': sha(path)}

for folder in ('engineering', 'repository-rechecks', 'cross-branch-manifests', 'cross-branch-manifests-v2'):
    for path in sorted((BASE / folder).rglob('*')):
        if path.is_file():
            copy(path, folder + '/' + path.relative_to(BASE / folder).as_posix())
for workspace in ('nine-case-replay', 'branch-4.0-manifest-replay', 'branch-4.1-manifest-replay'):
    for folder in ('inputs', 'runs', 'predictions'):
        source = BASE / workspace / folder
        if source.exists():
            for path in sorted(source.rglob('*')):
                if path.is_file():
                    copy(path, workspace + '/' + folder + '/' + path.relative_to(source).as_posix())
for branch, index in (('branch-3.1', BASE / 'nine-case-replay/repo-index'),
                       ('branch-4.0', BASE / 'branch-4.0-index'), ('branch-4.1', BASE / 'branch-4.1-index')):
    copy(index / 'summary.json', 'indexes/' + branch + '-summary.json')
    repo = BASE / (branch + '-source')
    assert subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']) == b''
    save(DEST / 'indexes' / (branch + '-binding.json'), {
        'repository': str(repo), 'head': subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip(),
        'clean': True, 'index_files_sha256': {name: sha(index / name) for name in ('summary.json', 'files.jsonl', 'symbols.jsonl', 'tests.jsonl')},
        'jsonl_omitted_from_archive': 'Large reconstructible index; preserve binding, source baseline, summary and all consumed result artifacts.'})
copy(BASE / 'supplemental-workspace/runs/v017-acceptance-check/validation-report.md', 'engineering/no-repo-validation.md')
for name in ('engineering-checks.py', 'supplemental-gates.py', 'repository-rechecks.py', 'source-selection-resume.py',
             'review-selection-differences.py', 'cross-branch-manifests.py', 'cross-branch-manifests-v2.py',
             'review-cross-branch-manifests.py', 'archive-acceptance.py'):
    copy(BASE / name, 'operators/' + name)
copy(BASE / 'acceptance-amendment-approval.json', 'acceptance-amendment-approval.json')
save(DEST / 'archive-note.json', {'status': 'development_acceptance_reconciled_with_explicit_amendment', 'date': '2026-10-30',
    'control_commit': engineering['control_commit'], 'control_clean': True, 'current_product_code_equal_to_clean_control': True,
    'old_checksum_entries_verified': old_count, 'full_tests': 571, 'nine_case_repository_non_regression': 'passed',
    'cross_branch_full_manifest_replay': 'FE/BE on 3.1 from nine-case replay plus four new 4.0/4.1 rows',
    'six_source_selection_rows': 'ordered core fields, companions and budgets equal; raw diagnostic count/field differences preserved and disclosed',
    'manifest_array_order_difference': '4.1 FE allowed-file order differs from 3.1; duplicate-free permission sets and exact required tests match. Preserve the initial order-sensitive comparison.',
    'known_nine_case_blocker_accuracy': selection['nine_case_report_limit'],
    '68716': 'issue_verified per separate strict verifier archive', '69490': 'baseline inapplicable, correctly blocked; explicitly user-approved acceptance amendment',
    'held_out_claim': False, 'full_branch_runtime_qualification_claim': False, 'release_ready_claim': False,
    'product_committed_or_pushed': False, 'version_bumped': False, 'release_role_approvals': False,
    'operator_preparation_failures_preserved': True, 'runtime_services_running': False,
    'paths': 'Original bound audit paths retained, not relocated executable runs.', 'copied_sources': mapping})
files = {path.relative_to(DEST).as_posix(): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
save(DEST / 'manifest.json', {'status': 'development_acceptance_reconciled_with_explicit_amendment', 'file_count': len(files), 'files': files})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_count}, indent=2))
