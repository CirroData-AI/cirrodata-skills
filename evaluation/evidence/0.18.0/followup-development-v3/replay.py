import collections
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

CONTROL = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(CONTROL))
import yaml
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
from cirrodata_skills.localization_investigation import investigate_run
from scripts.build_repo_index import build_index

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

expected = sys.argv[1]
assert git(CONTROL,'rev-parse','HEAD') == expected
def product_fingerprint():
    paths = git(CONTROL,'ls-files','cirrodata_skills','scripts','schemas','knowledge-map').splitlines()
    return {p:sha(CONTROL/p) for p in paths if (CONTROL/p).is_file()}
before_product = product_fingerprint()
source = CONTROL/'evaluation/global-investigation-v1'
lock = json.loads((source/'input-lock.json').read_bytes())
repos = {
 '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537':Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31'),
 '5dbec55b399c2c4323f565bb2c6745cacb574416':Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41')}
out = BASE/'evidence'
out.mkdir(exist_ok=False)
workspace = BASE/'workspace'
indexes = {}
for baseline,repo in repos.items():
    assert git(repo,'rev-parse','HEAD') == baseline
    assert not git(repo,'status','--porcelain','--untracked-files=all')
    index = Path('/private/tmp/cirrodata-v018-corrected-replay.TSfSGg')/('index-'+baseline[:7])
    from cirrodata_skills.index_binding import validate_index
    binding = validate_index(repo,index,baseline)
    atomic_write(out/('index-binding-'+baseline[:7]+'.json'),binding)
    indexes[baseline] = index
records = []
for case in lock['cases']:
    raw = (source/case['input']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == case['sha256'] and len(raw) == case['size_bytes']
    run_id = 'v018-dev-v3-'+case['case_id']
    target = workspace/'inputs'/run_id/'input.yaml'
    target.parent.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(source/case['input'],target)
    payload = yaml.safe_load(raw)
    contract = create_contract(workspace_value=str(workspace),run_id=run_id,
        repo_value=str(repos[case['baseline_commit']]),base_ref=case['baseline_commit'],
        query=payload['description'],evidence_values=[str(target)],control_root_value=str(CONTROL))
    result = {k:case[k] for k in ('case_id','baseline_commit','cohort')}
    result.update(input_sha256=case['sha256'],control_commit=expected)
    start = time.monotonic()
    try:
        report = investigate_run(workspace,run_id,relation_index=indexes[case['baseline_commit']],control_root=CONTROL)
        assert not report['allowed_files'] and not report['allowed_test_files'] and not report['required_tests']
        assert report['automatic_mutation_authorized'] is False
        report_path = out/(case['case_id']+'.report.json')
        atomic_write(report_path,report)
        result.update(outcome='report_produced',status=report['status'],report_sha256=sha(report_path),
            selected_files=len(report['files']),relation_hits=len(report['relation_evidence']),
            hypothesis_count=len(report['budget']['hypothesis_schedule']['hypotheses']),budget=report['budget'])
    except Exception as exc:
        result.update(outcome='blocked',error_type=type(exc).__name__,error=str(exc))
    result['elapsed_seconds'] = round(time.monotonic()-start,3)
    shutil.copyfile(contract,out/(case['case_id']+'.contract.json'))
    atomic_write(out/(case['case_id']+'.result.json'),result)
    records.append(result)
    print(case['case_id'],result['outcome'],result.get('status',result.get('error')),flush=True)
for repo in repos.values():
    assert not git(repo,'status','--porcelain','--untracked-files=all')
assert git(CONTROL,'rev-parse','HEAD') == expected
assert before_product == product_fingerprint()
atomic_write(out/'product-fingerprint.json',before_product)
atomic_write(out/'summary.json',{'control_commit':expected,'input_lock_sha256':sha(source/'input-lock.json'),
    'orchestrator_sha256':sha(Path(__file__)),'mode':'uncommitted_read_only_development_replay',
    'control_is_clean':False,'product_fingerprint_sha256':sha(out/'product-fingerprint.json'),
    'runtime_executed':False,'quality_acceptance':'not_evaluated_pending_independent_labels',
    'held_out_claim':False,'source_worktrees_unchanged':True,'cases':records,
    'outcomes':dict(collections.Counter(r.get('status',r['outcome']) for r in records))})
atomic_write(out/'inventory.json',{'files':[{'path':p.name,'sha256':sha(p),'size_bytes':p.stat().st_size}
    for p in sorted(out.iterdir()) if p.is_file()]})
print('DONE',out,flush=True)
