from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = BASE / 'clean-material-check'
OUT.mkdir()
sys.path.insert(0, str(ROOT))
from scripts.patch_verifier import build_report
from scripts.validate_artifact_contract import validate_path

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
assert commit == read(BASE / 'material-commit.json')['commit']
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
entries = 0
for inventory in sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS')):
    for line in inventory.read_text().splitlines():
        digest, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert sha(path) == digest
        blob = subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + path.relative_to(ROOT).as_posix()])
        assert hashlib.sha256(blob).hexdigest() == digest
        entries += 1
run = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')
repo = run.parents[2] / 'doris41'
paths = {name: run / relative for name, relative in {
    'manifest': 'patch-apply/patch-edit-manifest.json', 'execution': 'patch-execution/patch-execution-report.json',
    'runtime': 'test-runtime/test-runtime-preflight.json', 'tests': 'test-runs/test-execution-report.json',
    'verification': 'patch-verification/patch-verification-report.json'}.items()}
contracts = {name: validate_path(path, ROOT / 'schemas') for name, path in paths.items()}
assert all(item['status'] == 'pass' for item in contracts.values())
result = build_report(repo=repo, manifest=read(paths['manifest']), execution=read(paths['execution']),
    runtime_report=read(paths['runtime']), test_report=read(paths['tests']))
assert result['status'] == 'issue_verified' and not result['errors']
assert all(item['status'] == 'pass' for item in result['checks'])
with (OUT / 'readonly-verifier-recheck.json').open('x') as stream:
    json.dump(result, stream, indent=2)
    stream.write('\n')
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(ROOT), PYTHONPATH=str(ROOT))
command = [sys.executable, '-m', 'cirrodata_skills.cli', 'make', '--workspace', str(run.parents[1]),
    'validate-artifacts-strict', 'RUN_ID=development-68716-41-v6', f'CIRRODATA_REPO={repo}',
    'BASE_REF=5dbec55b399c2c4323f565bb2c6745cacb574416', 'ARTIFACT_PROFILE=patch-verified']
with (OUT / 'strict-patch-verified.log').open('xb') as stream:
    strict = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
assert strict.returncode == 0
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
proof = {'status': 'clean_material_commit_recheck_pass', 'commit': commit, 'git_inventory_entries_verified': entries,
    'git_blobs_match_raw_hashes': True, 'contracts': contracts, 'readonly_verifier_status': result['status'],
    'verifier_checks_passed': len(result['checks']), 'strict_patch_verified': True,
    'runtime_reexecuted': False, 'original_reports_unchanged': True, 'main_clean_before_after': True,
    'claim': 'Reconsumption of frozen runtime evidence, not a new Doris run or held-out result.'}
(OUT / 'summary.json').write_text(json.dumps(proof, indent=2) + '\n')
print(json.dumps({'status': proof['status'], 'commit': commit, 'entries': entries, 'verifier': result['status']}, indent=2))
