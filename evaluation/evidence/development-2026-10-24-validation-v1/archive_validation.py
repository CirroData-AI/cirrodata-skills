from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
out = root / 'evaluation/evidence/development-2026-10-24-validation-v1'
assert not out.exists()
tests = (base / 'engineering-tests.log').read_text()
assert 'Ran 536 tests' in tests and '\nOK\n' in tests and '\nFAILED' not in tests
cohort = json.loads((root / '.generated/evaluation/localization-non-regression.json').read_text())
assert len(cohort['cases']) == 9
assert 'Localization non-regression gate passed' in (base / 'existing-cohort-gate.log').read_text()
out.mkdir()
for source, name in ((base / 'engineering-tests.log', 'engineering-tests.log'),
                     (base / 'existing-cohort-gate.log', 'existing-cohort-gate.log'),
                     (root / '.generated/evaluation/localization-non-regression.json', 'existing-cohort-report.json'),
                     (Path(__file__), 'archive_validation.py')):
    shutil.copyfile(source, out / name)
manifest = {'status': 'development_validation_passed_uncommitted', 'tests_passed': 536,
    'new_archive_guard_tests': 4, 'evaluation_registry_tests_passed': 28, 'existing_cohort_cases': 9,
    'existing_cohort_non_regression': 'passed', 'post_release_state': 'passed',
    'control_head': subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip(),
    'development_source_dirty': True, 'first_replay_control_was_clean': True,
    'first_replay_archive': '../development-2026-10-24-two-families-v1/manifest.json',
    'first_blockers_not_overwritten': True, 'runtime_or_held_out_claim': False}
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
members = sorted(p for p in out.iterdir() if p.is_file())
(out / 'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.name + '\n' for p in members))
print(json.dumps(manifest, indent=2))
