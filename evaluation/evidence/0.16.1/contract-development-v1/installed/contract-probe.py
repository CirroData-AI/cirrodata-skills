import json
import os
import subprocess
import sys
from pathlib import Path

from cirrodata_skills import index_binding, release_binding

base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/private/tmp/cirrodata-v0161-smoke.njgxT5')
target = base / 'installed/target'
assert Path(index_binding.__file__).is_relative_to(target)
assert Path(release_binding.__file__).is_relative_to(target)
repo = base / 'fixture-repo'
repo.mkdir()

def git(*args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()

git('init', '-q')
git('config', 'user.name', 'Installed contract fixture')
git('config', 'user.email', 'fixture@example.invalid')
(repo / 'VERSION').write_text('0.16.1')
source = repo / 'be/src/functions/kernel.cpp'
source.parent.mkdir(parents=True)
source.write_text('int compute_shift(int value) { return value; }\n')
plan = repo / 'release/team-trial-plan.yaml'
plan.parent.mkdir()
payload = {'product_version': '0.16.1', 'scenarios': [], 'approvals': []}
plan.write_text(json.dumps(payload))
git('add', '.')
git('commit', '-qm', 'fixture candidate')
binding = release_binding.candidate_binding(repo, plan)
payload['candidate_binding'] = binding
payload['approvals'] = [{'role': role, 'status': 'approved',
    'candidate_binding_sha256': release_binding.binding_digest(binding)} for role in ('pilot_operator', 'release_owner')]
plan.write_text(json.dumps(payload))
git('add', '.')
git('commit', '-qm', 'fixture approvals')
assert release_binding.validate_binding(repo, plan) == []
cli = str(target / 'bin/cirrodata-skills')
subprocess.run([cli, 'make', '--workspace', str(base / 'fixture-workspace'), 'repo-index',
                'CIRRODATA_REPO=' + str(repo), 'RUN_ID=installed-contract-fixture'], check=True)
index = base / 'fixture-workspace/repo-index'
assert index_binding.validate_index(repo, index)['head_sha'] == git('rev-parse', 'HEAD')
source.write_text('int compute_shift(int value) { return value + 1; }\n')
git('add', '.')
git('commit', '-qm', 'fixture product changed')
assert release_binding.validate_binding(repo, plan)
try:
    index_binding.validate_index(repo, index)
except index_binding.IndexBindingError:
    pass
else:
    raise AssertionError('installed consumer reused stale index')
report = {'purpose': 'isolated_installed_contract_probe', 'status': 'passed',
    'modules_loaded_from_isolated_target': True, 'public_repo_index_producer_passed': True,
    'stale_index_rejected': True, 'stale_approval_rejected': True,
    'fixture_only_no_real_approvals_or_doris_changes': True, 'release_qualification': False}
(base / 'installed-contract-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
