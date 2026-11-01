import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
sys.path.insert(0, str(CONTROL))
import yaml
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write, run_git
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import QualificationError

SOURCE = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills/evaluation/global-investigation-v1')
lock = json.loads((SOURCE / 'input-lock.json').read_bytes())
assert run_git(CONTROL, 'rev-parse', 'HEAD') == lock['control_commit']
assert not run_git(CONTROL, 'status', '--porcelain')
out = BASE / 'evidence'
out.mkdir(exist_ok=False)
workspace = BASE / 'workspace'
records = []
for case in lock['cases']:
    run_id = 'v018-old-' + case['case_id']
    source = SOURCE / case['input']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == case['sha256']
    target = workspace / 'inputs' / run_id / 'input.yaml'
    target.parent.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source, target)
    payload = yaml.safe_load(target.read_bytes())
    repo = BASE / ('doris31' if case['baseline_commit'].startswith('7f5') else 'doris41')
    contract = create_contract(workspace_value=str(workspace), run_id=run_id, repo_value=str(repo),
                               base_ref=case['baseline_commit'], query=payload['description'],
                               evidence_values=[str(target)], control_root_value=str(CONTROL))
    start = time.monotonic()
    result = {'case_id': case['case_id'], 'input_sha256': case['sha256'], 'baseline_commit': case['baseline_commit']}
    try:
        report = investigate_run(workspace, run_id, control_root=CONTROL)
        assert report['allowed_files'] == [] and report['required_tests'] == []
        atomic_write(out / (case['case_id'] + '.report.json'), report)
        result.update(outcome='report_produced', investigation_status=report['status'],
                      assessment=report['review_assessment'], budget=report['budget'])
    except QualificationError as exc:
        result.update(outcome='blocked', error=str(exc))
    result['elapsed_seconds'] = round(time.monotonic()-start, 3)
    records.append(result)
    shutil.copyfile(contract, out / (case['case_id'] + '.contract.json'))
    atomic_write(out / (case['case_id'] + '.result.json'), result)
    print(case['case_id'], result['outcome'], result['elapsed_seconds'], flush=True)
for repo in (CONTROL, BASE / 'doris31', BASE / 'doris41'):
    assert not run_git(repo, 'status', '--porcelain')
atomic_write(out / 'summary.json', {'control_commit':lock['control_commit'],
    'input_lock_sha256': hashlib.sha256((SOURCE/'input-lock.json').read_bytes()).hexdigest(),
    'status':'old_control_read_only_baseline', 'runtime_executed':False, 'held_out_claim':False,
    'source_worktrees_unchanged':True, 'cases':records})
atomic_write(out / 'inventory.json', {'files': [
    {'path':p.name, 'sha256':hashlib.sha256(p.read_bytes()).hexdigest(), 'size_bytes':p.stat().st_size}
    for p in sorted(out.iterdir()) if p.is_file()]})
