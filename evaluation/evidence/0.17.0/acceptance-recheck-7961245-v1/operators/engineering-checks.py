from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent
CONTROL = Path('/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/control')
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
OUT = BASE / 'engineering'
OUT.mkdir()
env = dict(os.environ, PYTHONPATH=str(CONTROL))
env['PYTHONDONTWRITEBYTECODE'] = '1'
for key in ('RUN_ID', 'RUN_MANIFEST', 'CIRRODATA_WORKSPACE', 'RUN_DIR'):
    env.pop(key, None)
assert subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain']) == b''
before = subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain'])
checks = [
    ('01-tests', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py', '-v']),
    ('02-engineering-gates', ['make', 'validate-skills', 'validate-script-versions', 'validate-localization-debt', 'validate-release-state', f'PYTHON={sys.executable}']),
    ('03-nine-case-non-regression', ['make', 'evaluate-localization-non-regression', f'PYTHON={sys.executable}',
        f'LOCALIZATION_CURRENT_PREDICTIONS={OUT / "current-predictions"}', f'LOCALIZATION_CURRENT_REPORT={OUT / "localization-current.json"}',
        f'LOCALIZATION_COMPARISON_REPORT={OUT / "localization-comparison.json"}']),
    ('04-index-clue-controls', ['make', 'evaluate-index-ranking', 'evaluate-clue-impact', f'PYTHON={sys.executable}',
        f'INDEX_RANKING_REPORT={OUT / "index-ranking.json"}', f'CLUE_IMPACT_REPORT={OUT / "clue-impact.json"}']),
]
def run(item):
    name, command = item
    start = time.monotonic()
    with (OUT / (name + '.log')).open('xb') as log:
        result = subprocess.run(command, cwd=CONTROL, env=env, stdout=log, stderr=subprocess.STDOUT)
    value = {'name': name, 'returncode': result.returncode, 'seconds': round(time.monotonic() - start, 2), 'command': command}
    print(json.dumps(value), flush=True)
    return value
with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(run, checks))
with (OUT / '05-current-evidence-inventory.log').open('xb') as log:
    result = subprocess.run([sys.executable, '-m', 'unittest', 'tests.test_evidence_git_attributes'], cwd=ROOT,
        stdout=log, stderr=subprocess.STDOUT)
results.append({'name': '05-current-evidence-inventory', 'returncode': result.returncode})
assert subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain']) == b''
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == before
code_roots = ('scripts', 'cirrodata_skills', 'tests', 'schemas', 'knowledge-map', 'skills')
files = [p for directory in code_roots for p in (CONTROL / directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
mismatches = [p.relative_to(CONTROL).as_posix() for p in files if not (ROOT / p.relative_to(CONTROL)).is_file()
    or hashlib.sha256(p.read_bytes()).digest() != hashlib.sha256((ROOT / p.relative_to(CONTROL)).read_bytes()).digest()]
summary = {'status': 'passed' if all(item['returncode'] == 0 for item in results) and not mismatches else 'blocked',
    'control_commit': subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD'], text=True).strip(),
    'control_clean_before_after': True, 'current_worktree_preserved': True, 'product_files_compared': len(files),
    'product_code_mismatches': mismatches, 'results': results, 'scope': 'engineering/offline non-regression, not repository replay or held-out'}
(OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary), flush=True)
assert summary['status'] == 'passed'
