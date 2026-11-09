"""Development-only same-input probe; no labels or prior patches enter prediction."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys

CONTROL = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0, str(CONTROL))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
from cirrodata_skills.qualification import validate_document
import yaml

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=False)
packet = CONTROL / 'evaluation/global-investigation-labels-v4'
inputs = CONTROL / 'evaluation/global-investigation-v1'
lock = json.loads((inputs / 'input-lock.json').read_bytes())
cases = [{**r, 'input_path': inputs / r['input']} for r in lock['cases']]
extension = json.loads((packet / 'extension-inventory-v1.json').read_bytes())
cases.extend({**r, 'input_path': packet / r['input']['path'], 'sha256': r['input']['sha256']} for r in extension['cases'])
selected = {'issue-50939-numeric-date-cast', 'issue-51062-modulo-boundary',
            'issue-51168-create-view-analysis', 'issue-64803-string-split-return',
            'historical-auth-61631-v1', 'historical-auth-67345-v1'}
env = {
 '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537': ('/private/tmp/v018-protocol-build.Q96p9J/doris31', '/private/tmp/v018-final-clean.iFa2g6/investigation/index-7f5ba43'),
 'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c': ('/private/tmp/v018-domain-sources.bsqUS5/doris403', '/private/tmp/v018-final-clean.iFa2g6/extensions/index-e909629'),
 '4a9956e0a9355407b0388001b1f1d7c70ea22cd0': ('/private/tmp/v018-domain-sources.bsqUS5/doris_master_reported', '/private/tmp/v018-final-clean.iFa2g6/extensions/index-4a9956e')}
rows = []
for case in cases:
    if case['case_id'] not in selected:
        continue
    raw = case['input_path'].read_bytes()
    assert hashlib.sha256(raw).hexdigest() == case['sha256']
    repo, index = map(Path, env[case['baseline_commit']])
    assert subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip() == case['baseline_commit']
    assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
    run_id = case['case_id']
    payload = yaml.safe_load(raw)
    bound_input = out / 'workspace' / 'inputs' / run_id / case['input_path'].name
    bound_input.parent.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(case['input_path'], bound_input)
    contract = create_contract(workspace_value=str(out / 'workspace'), run_id=run_id,
        repo_value=str(repo), base_ref=case['baseline_commit'], query=payload['description'],
        evidence_values=[str(bound_input)], control_root_value=str(CONTROL))
    report = investigate_run(out / 'workspace', run_id, relation_index=index, control_root=CONTROL)
    target = out / (run_id + '.report.json')
    atomic_write(target, report)
    validate_document(CONTROL, target, 'localization-investigation-v2.schema.json')
    assert not report['allowed_files'] and not report['required_tests'] and not report['automatic_mutation_authorized']
    assert report['budget']['inspected_bytes'] <= 262144
    rows.append({'case_id': run_id, 'input_sha256': case['sha256'], 'baseline_commit': case['baseline_commit'],
        'report_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'paths': [r['path'] for r in report['files']], 'development_only': True})
    print(run_id, 'PASS', flush=True)
atomic_write(out / 'summary.json', {'status': 'development_comparison_not_formal_acceptance',
    'cases': rows, 'labels_consumed_by_predictor': False, 'old_predictions_overwritten': False,
    'new_human_approvals': 0, 'allowed_files': [], 'required_tests': [], 'release_ready': False})
