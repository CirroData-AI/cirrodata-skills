"""Exact-clean-control replay of two already frozen non-defect semantics assets."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
EXPECTED = 'f86ca922dc8b4ddd70dbc1610f50f7c5e95bc6ba'
REPO = Path('/private/tmp/v018-protocol-build.Q96p9J/doris31')
BASELINE = '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
sys.path.insert(0, str(CONTROL))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
import yaml
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def git(repo, *args): return subprocess.check_output(['git', '-C', str(repo), *args]).decode().strip()
def clean():
    assert git(CONTROL, 'rev-parse', 'HEAD') == EXPECTED and not git(CONTROL, 'status', '--porcelain', '--untracked-files=all')
    assert git(REPO, 'rev-parse', 'HEAD') == BASELINE and not git(REPO, 'status', '--porcelain', '--untracked-files=all')

clean()
out = BASE / 'semantic-assets/evidence'
out.mkdir(parents=True, exist_ok=False)
workspace = BASE / 'semantic-assets/workspace'
source = CONTROL / 'evaluation/global-investigation-v3'
lock = json.loads((source / 'input-lock.json').read_bytes())
index = BASE / 'investigation' / ('index-' + BASELINE[:7])
assert (index / 'summary.json').is_file()
rows = []
for case in lock['cases']:
    assert not case['real_defect_claim'] and not case['eligible_for_original_real_case_gate']
    raw = source / case['input']
    assert sha(raw) == case['sha256'] and raw.stat().st_size == case['size_bytes']
    run_id = 'v018-clean-' + case['case_id']
    target = workspace / 'inputs' / run_id / 'input.yaml'
    target.parent.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(raw, target)
    contract = create_contract(workspace_value=str(workspace), run_id=run_id, repo_value=str(REPO),
        base_ref=BASELINE, query=yaml.safe_load(raw.read_bytes())['description'],
        evidence_values=[str(target)], control_root_value=str(CONTROL))
    report = investigate_run(workspace, run_id, relation_index=index, control_root=CONTROL)
    report_path = out / (case['case_id'] + '.report.json')
    atomic_write(report_path, report)
    validate_document(CONTROL, report_path, 'localization-investigation-v2.schema.json')
    assert not any(report[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized'))
    old_path = CONTROL / 'evaluation/evidence/0.18.0/business-navigation-development-v1/v018-business-navigation-v1/asset-first' / (case['case_id'] + '.json')
    old = json.loads(old_path.read_bytes())
    old_contract = CONTROL / 'evaluation/evidence/0.18.0/business-navigation-development-v1/v018-business-navigation-v1/workspace/runs' / case['case_id'] / 'repair-cycle-input.json'
    prior = json.loads(old_contract.read_bytes())
    assert prior['query'] == json.loads(contract.read_bytes())['query']
    assert prior['evidence'][0]['sha256'] == case['sha256']
    assert old['baseline_commit'] == report['baseline_commit'] == BASELINE
    for key in ('max_files', 'max_terms', 'max_inspected_files', 'max_blob_bytes', 'max_source_bytes'):
        assert old['budget'][key] == report['budget'][key]
    shutil.copyfile(contract, out / (case['case_id'] + '.contract.json'))
    rows.append({'case_id': case['case_id'], 'baseline_commit': BASELINE,
        'input_sha256': case['sha256'], 'control_commit': EXPECTED, 'report_sha256': sha(report_path),
        'status': report['status'], 'old_report_sha256': sha(old_path),
        'same_input_query_baseline_source_budgets': True, 'permissions_empty': True,
        'old_first_prediction_reused_not_regenerated': True, 'eligible_for_original_real_case_gate': False})
    print(case['case_id'], report['status'], flush=True)
clean()
atomic_write(out / 'summary.json', {'control_commit': EXPECTED, 'control_worktree_clean': True,
    'asset_input_lock_sha256': sha(source / 'input-lock.json'), 'cases': rows,
    'runtime_executed': False, 'real_defect_or_held_out_claim': False, 'automatic_mutation_authorized': False})
shutil.copyfile(Path(__file__), out / Path(__file__).name)
atomic_write(out / 'inventory.json', {'files': [{'path': p.name, 'size_bytes': p.stat().st_size,
    'sha256': sha(p)} for p in sorted(out.iterdir()) if p.is_file()]})
