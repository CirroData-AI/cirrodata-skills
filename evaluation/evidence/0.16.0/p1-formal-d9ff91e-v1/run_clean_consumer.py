"""Adapt only runner paths/phase metadata; execute unchanged committed product."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
EXPECTED = 'd9ff91e118989cd2162a673281ea4b7f37436981'
RECIPE = 'evaluation/evidence/0.16.0/admission-review-development-v1/replay_p1.py'
def git(*args):
    return subprocess.check_output(['git', '-C', str(CONTROL), *args], text=True).strip()
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
assert git('rev-parse', 'HEAD') == EXPECTED
assert git('status', '--porcelain=v1') == ''
module = subprocess.check_output([sys.executable, '-c',
    'import cirrodata_skills.evaluation_registry as r; print(r.__file__)'], cwd=CONTROL, text=True).strip()
assert Path(module).resolve() == CONTROL / 'cirrodata_skills/evaluation_registry.py'
original = (CONTROL / RECIPE).read_text()
assert original == subprocess.check_output(['git', '-C', str(CONTROL), 'show', f'{EXPECTED}:{RECIPE}'], text=True)
adaptations = [
    ("ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')", f'ROOT = Path({str(CONTROL)!r})'),
    ("'source_dirty': True", "'source_dirty': False"),
    ("'purpose': 'development_post_freeze_admission_consumer_replay'", "'purpose': 'clean_commit_post_freeze_admission_consumer_replay'"),
    ('This is a dirty development replay, not a clean-commit acceptance or release readiness.',
     'This consumer replay is bound to a verified clean control commit; it is not release readiness.'),
]
adapted = original
for old, new in adaptations:
    assert adapted.count(old) == 1
    adapted = adapted.replace(old, new)
# This generated operational copy never edits the committed helper or product.
runner = BASE / 'adapted_replay_p1.py'
runner.write_text(adapted)
results = BASE / 'consumer'
results.mkdir()
command = [sys.executable, str(runner), str(results)]
process = subprocess.run(command, cwd=CONTROL, capture_output=True, text=True)
(BASE / 'consumer-command.log').write_text(process.stdout + process.stderr)
assert process.returncode == 0, process.stderr
assert git('rev-parse', 'HEAD') == EXPECTED and git('status', '--porcelain=v1') == ''
report = json.loads((results / 'replay-report.json').read_text())
assert not report['source_dirty'] and report['control_base_commit'] == EXPECTED
assert report['problem_families'] == 2 and report['denominator_and_first_outcomes_unchanged']
for name, value in report['source_files_sha256'].items():
    raw = (CONTROL / name).read_bytes()
    committed = subprocess.check_output(['git', '-C', str(CONTROL), 'show', f'{EXPECTED}:{name}'])
    assert raw == committed and digest(raw) == value
record = {
    'authoritative': False, 'purpose': 'clean_commit_P1_formal_consumer_recheck',
    'control_commit': EXPECTED, 'control_tree': git('rev-parse', 'HEAD^{tree}'),
    'control_clean_before_after': True, 'source_dirty': False,
    'product_module_loaded_from_clean_checkout': module,
    'source_files_sha256': report['source_files_sha256'],
    'original_recipe_sha256': digest(original.encode()), 'adapted_recipe_sha256': digest(adapted.encode()),
    'operational_recipe_adaptations': [{'old': old, 'new': new} for old, new in adaptations],
    'product_code_modified': False, 'first_predictions_regenerated': False,
    'first_records_unchanged': True, 'problem_families': 2, 'appended_reviews': 4,
    'stale_parent_rejections': 2, 'public_pollution_reversal_rejections': 2,
    'version_applicability': 'unknown_preserved', 'independent_held_out': False,
    'new_human_eligibility_approval': False, 'runtime_execution': False,
    'doris_worktree_accessed_or_modified': False, 'release_authorized': False,
}
(BASE / 'clean-consumer-proof.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
