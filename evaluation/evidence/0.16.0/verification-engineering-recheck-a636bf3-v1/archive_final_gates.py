from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
control = base / 'control'
output = project / 'evaluation/evidence/0.16.0/verification-engineering-recheck-a636bf3-v1'
assert not output.exists()
output.mkdir()
for name in ('final-engineering-gates.log', 'final-engineering-gates-canonical-v2.log'):
    shutil.copy2(base / name, output / name)
canonical = (base / 'final-engineering-gates-canonical-v2.log').read_text()
assert 'Ran 477 tests' in canonical and '\nOK\n' in canonical
assert 'Localization non-regression gate passed' in canonical
assert 'Index ranking benchmark: passed (4 controlled cases)' in canonical
assert 'Script version inventory valid: 48 scripts' in canonical
assert 'Localization debt gate valid' in canonical
first = (base / 'final-engineering-gates.log').read_text()
assert 'FAILED (failures=1)' in first and 'test_explicit_run_id_is_preserved' in first
for name in ('localization-current.json', 'localization-non-regression.json', 'index-ranking-current.json'):
    shutil.copy2(control / '.generated/evaluation' / name, output / name)
predictions = output / 'current-predictions'
shutil.copytree(control / '.generated/evaluation/current-predictions', predictions)
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain'])
report = {'authoritative': False, 'purpose': 'source_engineering_recheck_after_verified_historical_pair',
    'control_commit': subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD'], text=True).strip(),
    'consumer_control_clean': True, 'primary_project_worktree_clean': False,
    'canonical_source_make_gate': {'unit_tests': 477, 'status': 'passed', 'skills': 5, 'script_versions': 48,
        'development_cohort_cases': 9, 'localization_non_regression': 'passed', 'controlled_index_cases': 4,
        'localization_debt': 'passed'},
    'initial_wrapper_invocation': {'status': 'failed', 'unit_test_failures': 1,
        'test': 'MakeRunIdTest.test_explicit_run_id_is_preserved',
        'cause': 'CLI caller workspace exports RUNS_ROOT to nested make; this source-only fixture assumes the default ./.skill-runs/runs path. It correctly observes caller workspace behavior but its default-path assertion fails under this invocation.',
        'canonical_recheck': 'Documented source make test entry, without CLI caller workspace override, passes all 477 unchanged tests.',
        'test_or_product_source_changed': False,
        'not_reached_argument': 'The initial command also listed an unsupported evaluate-index-ranking-baseline target, but execution stopped at test before reaching it. Canonical invocation uses evaluate-index-ranking.'},
    'notes': ['Do not claim every invocation passed; the wrapper-specific fixture failure is retained for engineering review.',
        'No tests were edited or weakened. Canonical source make targets are the documented unit-test/release-check entry.',
        'Nine development/non-regression cases and four controlled index cases are not independent held-out evaluation.',
        'Reports are audit-only outputs, not permitted future Candidate inputs. No evaluator label file is copied.',
        'This is not release-package/readiness and creates no tag/Release.']}
(output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
shutil.copy2(Path(__file__), output / 'archive_final_gates.py')
(output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()))
print(output)
