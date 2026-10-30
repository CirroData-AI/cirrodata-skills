from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
modules = ['tests.test_v0161_contracts', 'tests.test_patch_executor', 'tests.test_patch_verifier',
    'tests.test_commit_planner', 'tests.test_localization_review', 'tests.test_v017_review_bridge',
    'tests.test_candidate_quality_gate', 'tests.test_test_runtime_preflight']
path = BASE / 'controlled-contracts.log'
with path.open('xb') as stream:
    result = subprocess.run([sys.executable, '-m', 'unittest', '-v', *modules], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
text = path.read_text()
assert result.returncode == 0 and '\nOK\n' in text
count = int(re.search(r'Ran (\d+) tests', text).group(1))
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
report = {'status': 'passed', 'source_commit': commit, 'tests_passed': count, 'modules': modules,
    'completed_at': datetime.now(timezone.utc).isoformat(), 'log_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
    'validation_kind': 'controlled_contract_tests', 'live_cloud_fault_injection': False,
    'fixture_tokens_are_not_human_release_approvals': True, 'doris_mutation': False}
(BASE / 'controlled-contracts-result.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2), flush=True)
