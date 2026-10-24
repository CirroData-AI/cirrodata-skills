from pathlib import Path
import hashlib
import json
import shutil

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
out = root / 'evaluation/evidence/development-2026-10-24-v2-validation'
assert not out.exists()
text = (base / 'final-545-tests.log').read_text()
assert 'Ran 545 tests' in text and '\nOK\n' in text and '\nFAILED' not in text
gates = Path('/private/tmp/cirrodata-generalization-v2-gates.log').read_text()
for marker in ('Localization non-regression gate passed', 'Index ranking benchmark: passed',
               'Controlled clue comparison: passed', 'Localization debt gate valid',
               'Post-release documentation and tag state are consistent.', 'Script version inventory valid: 48 scripts',
               'Skill product valid: 5 skills'):
    assert marker in gates
v2 = root / 'evaluation/evidence/development-2026-10-24-two-families-v2'
comparison = json.loads((v2 / 'comparison.json').read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for relative, digest in comparison['source_files'].items():
    assert sha(root / relative) == digest
out.mkdir()
for original, name in ((base / 'final-545-tests.log', 'final-545-tests.log'),
                       (Path('/private/tmp/cirrodata-generalization-v2-gates.log'), 'engineering-gates.log'),
                       (root / 'tests/test_development_supplement.py', 'test_development_supplement.py'),
                       (Path(__file__), 'archive_validation.py')):
    shutil.copyfile(original, out / name)
manifest = {'status': 'development_validation_passed_uncommitted', 'tests_passed': 545,
    'new_generic_tests': 9, 'asset_guards_extended': 4,
    'cohort_cases': 9, 'controlled_index_cases': 4, 'clue_families': 2, 'primary_clue_observations': 8,
    'all_engineering_gates_passed': True, 'control_head': comparison['control_plane']['head'],
    'source_dirty': True, 'source_hashes_match_v2_comparison': True,
    'comparison_sha256': sha(v2 / 'comparison.json'), 'first_v1_archive_unchanged': True,
    'formal_clean_replay': False, 'multi_python_ci': 'not_run', 'database_runtime': 'not_run',
    'full_manifest_predictions': 0, 'held_out_acceptance': 'not_evaluated'}
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
members = sorted(p for p in out.iterdir() if p.is_file())
(out / 'SHA256SUMS').write_text(''.join(sha(p) + '  ' + p.name + '\n' for p in members))
print(json.dumps(manifest, indent=2))
