"""Replay six unchanged selector arms; explicitly reuse, not rerun, the nine-case phase."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
prior = Path('/private/tmp/v018-retrieval-clean.QQXOfu')
source = prior / 'non-regression-repaired/replay.py'
raw = source.read_text()
old = str(prior / 'control')
assert raw.count(old) == 1
raw = raw.replace(old, str(base / 'control'))
start = raw.index(" if branch == 'branch-4.0':")
end = raw.index(" binding=json.loads", start)
replacement = f''' from cirrodata_skills.index_binding import validate_index
 index = Path({{
  'branch-3.1': {str(prior / 'non-regression/index-branch-3.1')!r},
  'branch-4.0': {str(prior / 'non-regression-repaired/index-branch-4.0')!r},
  'branch-4.1': '/private/tmp/v018-final-clean.iFa2g6/non-regression/index-branch-4.1'}}[branch])
 validate_index(repo,index,baseline)
'''
raw = raw[:start] + replacement + raw[end:]
raw = raw.replace('reused hash-verified completed nine-case phase from the same clean commit',
    'reused exact nine-case phase from a7e265c with unchanged relevant producers')
raw = raw.replace("'nine_case_repository_replay':'passed'", "'nine_case_repository_replay':'reused_unchanged_producers_from_a7e265c'")
changed = subprocess.check_output(['git', '-C', str(base / 'control'), 'diff', '--name-only',
    'a7e265c9bd36a83e58a42dad6f671dcb449deb46', '429e9c1e9b690e1c3f6e1b567b3ad26611628b37',
    '--', 'scripts', 'schemas', 'knowledge-map']).decode()
assert not changed
directory = base / 'non-regression'
directory.mkdir(exist_ok=False)
target = directory / 'replay.py'
with target.open('x') as handle:
    handle.write(raw)
with (directory / 'launch.log').open('xb') as handle:
    result = subprocess.run([sys.executable, '-B', str(target), '429e9c1e9b690e1c3f6e1b567b3ad26611628b37'],
        cwd=base / 'control', env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
        stdout=handle, stderr=subprocess.STDOUT)
record = {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'returncode': result.returncode,
    'nine_case_phase': 'reused_not_executed', 'nine_case_control_commit': 'a7e265c9bd36a83e58a42dad6f671dcb449deb46',
    'scripts_schemas_and_knowledge_map_unchanged': True,
    'changed_initial_investigation_functions_not_used_by_nine_case_producers': True,
    'six_branch_selector_arms_rerun': True}
with (directory / 'reuse-proof.json').open('x') as handle:
    handle.write(json.dumps(record, indent=2) + '\n')
assert result.returncode == 0
print('SIX_SELECTOR_ARMS_PASSED_NINE_CASE_UNCHANGED_PRODUCER_REUSE')
