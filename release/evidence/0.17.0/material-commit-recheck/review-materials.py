from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

inventories = sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'))
entries = []
for inventory in inventories:
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert path.resolve().is_relative_to(inventory.parent.resolve()) and not path.is_symlink() and path.is_file()
        assert sha(path) == expected
        entries.append(path)
assert len(entries) == 1427
expected_docs = ['CHANGELOG.md', 'docs/v0.17.0-scope-freeze.md', 'docs/v0.17.0-v6-review-consumption.md',
    'docs/v0.17.0-69490-baseline-applicability.md', 'docs/v0.17.0-plan-audit.md', 'docs/v0.17.0-v6-candidate-checkpoint.md',
    'docs/v0.17.0-v6-executor-apply.md', 'docs/v0.17.0-v6-formal-verification.md', 'docs/v0.17.0-v6-runtime-validation.md']
expected_archives = ['69490-baseline-applicability-7961245-v1', 'acceptance-recheck-7961245-v1',
    'candidate-v6-7961245-v1', 'executor-apply-v6-7961245-v1', 'formal-verification-v6-7961245-v1', 'runtime-v6-7961245-v1']
stage_paths = expected_docs + ['evaluation/evidence/0.17.0/' + name for name in expected_archives]
changed = subprocess.check_output(['git', '-C', str(ROOT), 'diff', '--name-only'], text=True).splitlines()
assert set(changed).issubset(expected_docs)
untracked = subprocess.check_output(['git', '-C', str(ROOT), 'ls-files', '--others', '--exclude-standard', '-z']).decode().split('\0')
untracked = [x for x in untracked if x]
assert all(x in expected_docs or any(x.startswith('evaluation/evidence/0.17.0/' + name + '/') for name in expected_archives) for x in untracked)
for relative in untracked:
    path = ROOT / relative
    assert path.is_file() and not path.is_symlink()
    assert path.suffix.lower() not in {'.jar', '.class', '.o', '.a', '.so', '.dylib', '.sqlite'}
    assert path.stat().st_size < 5 * 1024 * 1024, relative
    data = path.read_bytes()
    assert b'\0' not in data, relative
assert subprocess.check_output(['git', '-C', str(ROOT), 'diff', '--cached', '--name-only']) == b''
for name, command in (
    ('inventory-test.log', [sys.executable, '-m', 'unittest', 'tests.test_evidence_git_attributes']),
    ('release-state.log', ['make', 'validate-release-state', f'PYTHON={sys.executable}']),
    ('diff-check.log', ['git', 'diff', '--check'])):
    with (BASE / name).open('xb') as stream:
        result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, name
report = {'status': 'review_pass', 'head_before': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
    'checksum_entries_verified': len(entries), 'inventories_verified': len(inventories),
    'new_untracked_paths_reviewed': len(untracked), 'only_docs_and_six_audit_archives': True,
    'no_binary_or_database_payloads': True, 'stage_paths': stage_paths,
    'claim': '68716 issue_verified; 69490 baseline-inapplicable blocked per explicit user approval. No held-out/full-branch/full-Maven claim.'}
(BASE / 'material-review.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
