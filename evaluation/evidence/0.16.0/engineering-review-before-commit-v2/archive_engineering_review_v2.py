from pathlib import Path
import hashlib
import json
import shutil
import subprocess


base = Path(__file__).resolve().parent
project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
root = project / 'evaluation/evidence/0.16.0'
output = root / 'engineering-review-before-commit-v2'
assert not output.exists()
pending = subprocess.check_output(
    ['git', '-C', str(project), 'diff', '--cached', '--name-only'], text=True
).splitlines()
directories = sorted({project / Path(*Path(path).parts[:4]) for path in pending
                      if path.startswith('evaluation/evidence/0.16.0/')})
assert len(directories) == 9
checks = []
for directory in directories:
    expected = {}
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        digest, relative = line.split('  ', 1)
        path = directory / relative
        assert path.resolve().is_relative_to(directory.resolve())
        assert not path.is_symlink() and path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
        assert relative not in expected
        expected[relative] = digest
    actual = {path.relative_to(directory).as_posix() for path in directory.rglob('*')
              if path.is_file() and path.name != 'SHA256SUMS'}
    assert set(expected) == actual
    assert json.loads((directory / 'manifest.json').read_text())['authoritative'] is False
    checks.append({'directory': directory.relative_to(project).as_posix(),
                   'files': len(actual), 'all_hashes_match': True})
logs = ('project-review-final-canonical-v3.log', 'project-review-final-wrapper-v3.log')
for name in logs:
    log = (base / name).read_text()
    assert 'Ran 481 tests' in log and '\nOK\n' in log
    assert 'FAILED (failures=' not in log
assert subprocess.check_output(['git', '-C', str(project), 'diff', 'HEAD', '--name-only', '--',
    'scripts', 'cirrodata_skills', 'Makefile', 'schemas', 'skills']) == b''
subprocess.run(['git', '-C', str(project), 'diff', '--cached', '--check'], check=True)
output.mkdir()
for name in logs:
    shutil.copy2(base / name, output / name)
for relative in ('.gitattributes', 'tests/test_make_run_id.py', 'tests/test_evidence_git_attributes.py'):
    target = output / 'reviewed-files' / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(project / relative, target)
report = {
    'authoritative': False,
    'purpose': 'final_precommit_engineering_review_after_immutable_evidence_git_attributes',
    'review_base_commit': subprocess.check_output(['git', '-C', str(project), 'rev-parse', 'HEAD'], text=True).strip(),
    'source_dirty': True,
    'review_status': 'no_new_blocking_findings',
    'canonical_unit_tests_passed': 481, 'wrapped_unit_tests_passed': 481,
    'previous_archives': checks,
    'old_frozen_evidence_preserved': True,
    'product_runtime_code_changed': False,
    'git_attributes_scope': 'evaluation/evidence/** -text -whitespace',
    'regression_assertions': [
        'Frozen CRLF and trailing whitespace remain byte-identical with core.autocrlf=true.',
        'Product source trailing whitespace still fails git diff --cached --check.',
        'Both default workspace isolation and explicit caller root/run-ID precedence are tested.'
    ],
    'authorization': {'skills_project_commit': True, 'push': False, 'doris_commit': False,
                      'version_bump': False, 'release': False},
    'limitations': [
        'FE/BE runtime verification remains bound to clean a636bf3; no retroactive runtime claim for this dirty review.',
        'Earlier 479-test engineering phase and old runtime failures remain immutable.',
        'Scoped Git attributes preserve raw audit bytes; they do not change Doris patch checks or product execution authority.'
    ]
}
(output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
shutil.copy2(Path(__file__), output / Path(__file__).name)
(output / 'SHA256SUMS').write_text(''.join(
    hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()
))
print(json.dumps({'output': str(output), 'previous_archives_checked': len(checks), 'tests_each': 481}))
