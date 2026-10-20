from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
output = project / 'evaluation/evidence/0.16.0/engineering-review-before-commit-v1'
assert not output.exists()
output.mkdir()
for name in ('project-review-canonical-gates.log', 'project-review-wrapper-gates.log',
             'project-review-validation.log', 'pending-evidence-review.json', 'review_pending_evidence.py'):
    shutil.copy2(base / name, output / name)
shutil.copy2(base / 'project-review-validation/validation-report.md', output / 'no-repo-validation.md')
for name in ('project-review-canonical-gates.log', 'project-review-wrapper-gates.log'):
    log = (base / name).read_text()
    assert 'Ran 479 tests' in log and '\nOK\n' in log and 'FAILED (failures=' not in log
checks = json.loads((base / 'pending-evidence-review.json').read_text())
assert checks['archive_count'] == 8 and checks['all_hashes_match']
assert not checks['credential_pattern_hits'] and not checks['large_runtime_binary_hits']
assert subprocess.check_output(['git', '-C', str(project), 'diff', '--name-only', '--', 'scripts', 'cirrodata_skills', 'Makefile', 'schemas', 'skills']) == b''
code = project / 'tests/test_make_run_id.py'
manifest = {'authoritative': False, 'purpose': 'engineering_review_and_scoped_test_fixture_fix_before_commit',
    'review_base_commit': subprocess.check_output(['git', '-C', str(project), 'rev-parse', 'HEAD'], text=True).strip(),
    'reviewed_prior_local_commits': ['95ace35689c3c0bb05acb3d5c495be196d789e65', '7b0795e079125ada91b2feccff53d2e584342a17', 'a636bf3f6f3f51a7df1e861db6ec98e873e4985b'],
    'review_status': 'no_new_blocking_findings', 'source_dirty': True,
    'fixture_file': 'tests/test_make_run_id.py', 'fixture_sha256': hashlib.sha256(code.read_bytes()).hexdigest(),
    'product_runtime_code_changed': False, 'canonical_unit_tests_passed': 479, 'wrapped_unit_tests_passed': 479,
    'localization_non_regression_cases': 9, 'controlled_index_cases': 4,
    'skills_valid': 5, 'script_versions_valid': 48, 'localization_debt_gate': 'passed',
    'validate_no_repo': {'blocked': 0, 'errors': 0, 'warnings': ['REPO_DIR_NOT_PROVIDED (intentional source-only validation)']},
    'old_frozen_evidence_preserved': True,
    'authorization': {'skills_project_commit': True, 'push': False, 'doris_commit': False, 'version_bump': False, 'release': False},
    'notes': ['The old wrapper test failure is retained in its immutable phase archive; this new phase demonstrates the scoped fixture correction.',
        'Default-path tests explicitly isolate ambient Make/workspace variables; independent positive/negative assertions preserve caller-owned roots and run-ID precedence.',
        'No production workspace behavior, runtime authority, routing rules, Executor gate or regression semantics changed.',
        'FE/BE issue_verified runtime evidence remains bound to the earlier clean a636bf3 control clone, not retroactively to this dirty pre-commit state.',
        'The eight existing pending archives all match their original SHA inventories, including the explicitly preserved small frozen test UDF dependency.',
        'This artifact is a pre-commit audit, not release-package/readiness or a new held-out claim.']}
(output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
shutil.copy2(Path(__file__), output / 'archive_engineering_review.py')
(output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()))
print(output)
