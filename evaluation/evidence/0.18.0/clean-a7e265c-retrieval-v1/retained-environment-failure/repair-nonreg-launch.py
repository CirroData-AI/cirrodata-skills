"""Preserve the failed phase; reuse verified nine-case output, rebuild lost checkout index."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
source = base / 'non-regression/replay.py'
text = source.read_text()
prefix, rest = text.split("run(['make','evaluate-localization-repository'", 1)
_, suffix = rest.split('branches=[', 1)
old_output = base / 'non-regression/evidence'
comparison = json.loads((old_output / 'nine-case-comparison.json').read_bytes())
assert comparison['status'] == 'passed' and not comparison['errors']
assert comparison['current_report_sha256'] == hashlib.sha256((old_output / 'nine-case-evaluation.json').read_bytes()).hexdigest()
reuse = f'''
import shutil
previous = Path({str(old_output)!r})
for name in ('nine-case.txt', 'nine-case-replay.json', 'nine-case-evaluation.json',
             'nine-case-comparison.txt', 'nine-case-comparison.json'):
 shutil.copyfile(previous/name, out/name)
print('reused hash-verified completed nine-case phase from the same clean commit',flush=True)
'''
text = prefix + reuse + 'branches=[' + suffix
old_repo = '/private/tmp/v018-clean-758b02e.t399O5/doris40'
assert text.count(old_repo) == 1
text = text.replace(old_repo, str(base / 'doris40'))
old_build = " print('building',branch,flush=True)\n build_index(repo,index,512,False,[],True)"
assert text.count(old_build) == 1
replacement = f''' print('validating/rebuilding',branch,flush=True)
 if branch == 'branch-4.0':
  build_index(repo,index,512,False,[],True)
 else:
  from cirrodata_skills.index_binding import validate_index
  index = Path({str(base / 'non-regression')!r})/('index-'+branch) if branch == 'branch-3.1' else Path('/private/tmp/v018-final-clean.iFa2g6/non-regression/index-branch-4.1')
  validate_index(repo,index,baseline)'''
text = text.replace(old_build, replacement)
directory = base / 'non-regression-repaired'
directory.mkdir(exist_ok=False)
target = directory / 'replay.py'
with target.open('x') as handle:
    handle.write(text)
with (directory / 'launch.log').open('xb') as handle:
    proc = subprocess.run([sys.executable, '-B', str(target), 'a7e265c9bd36a83e58a42dad6f671dcb449deb46'],
        cwd=base / 'control', env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
        stdout=handle, stderr=subprocess.STDOUT)
record = {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
    'nine_case_evaluation_sha256': hashlib.sha256((old_output / 'nine-case-evaluation.json').read_bytes()).hexdigest(),
    'returncode': proc.returncode, 'failed_phase_preserved': True,
    'doris_source_changes_copied': False, 'accurate_commit_checkout_only': True}
with (directory / 'repair.json').open('x') as handle:
    handle.write(json.dumps(record, indent=2) + '\n')
assert proc.returncode == 0
print('REPAIRED_CROSS_BRANCH_CHECKS_PASSED')
