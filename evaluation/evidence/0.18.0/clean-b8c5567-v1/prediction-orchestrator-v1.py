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
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.qualification import validate_document

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

expected = sys.argv[1]
assert git(CONTROL,'rev-parse','HEAD') == expected
assert not git(CONTROL,'status','--porcelain','--untracked-files=all')
source = CONTROL/'evaluation/global-investigation-v1'
lock = json.loads((source/'input-lock.json').read_bytes())
extension = CONTROL/'evaluation/global-investigation-v2'
extension_lock = json.loads((extension/'input-lock.json').read_bytes())
for case in extension_lock['cases']:
    lock['cases'].append({**case,'cohort':'auth_transaction_development_extension'})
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
    index = BASE/('index-'+baseline[:7])
    print('building shared index',baseline,flush=True)
    summary = build_index(repo,index,512,False,[],True)
    atomic_write(out/('index-binding-'+baseline[:7]+'.json'),summary['repository_binding'])
    indexes[baseline] = index
records = []
for case in lock['cases']:
    input_source = extension if case.get('cohort') == 'auth_transaction_development_extension' else source
    raw = (input_source/case['input']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == case['sha256'] and len(raw) == case['size_bytes']
    run_id = 'v018-clean-'+case['case_id']
    target = workspace/'inputs'/run_id/'input.yaml'
    target.parent.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(input_source/case['input'],target)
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

# Every prediction above was frozen before evaluator comparisons or interpretation.
cycle_rows = []
for case in lock['cases']:
    if case['case_id'] not in {'issue-51008-distribution-column-length','issue-51168-create-view-analysis',
                               'issue-51188-mysql-local-infile','issue-66419-mysql-load-reserved-identifier'}:
        continue
    case_id = case['case_id']
    report_path = out/(case_id+'.report.json')
    report = validate_document(CONTROL,report_path,'localization-investigation-v2.schema.json')
    run_id = report['run_id']
    proposals = report['budget']['hypothesis_schedule']['query_proposals']
    assert proposals, case_id
    source = workspace/'inputs'/run_id/'investigation.json'
    shutil.copyfile(report_path,source)
    selection = prepare_proposal(workspace,run_id,source,sha(source),proposals[0]['id'],control_root=CONTROL)
    plan = append_action(workspace,run_id,Path(selection['action_request']),control_root=CONTROL)
    def fresh_status():
        return json.loads(subprocess.check_output([sys.executable,'-m','cirrodata_skills.cli','replay',
             'investigation-status','--workspace',str(workspace),'--run-id',run_id],cwd=CONTROL))
    pending = fresh_status()
    assert pending['next_step']['step']=='read_pending_fragments'
    fragment = inspect_next(workspace,run_id,Path(selection['fragment_request']),control_root=CONTROL)
    ready = fresh_status()
    assert ready['next_step']['step']=='assess_existing_fragments'
    assessment_path = source.parent/'assessment.json'
    atomic_write(assessment_path,{'outcome':'inconclusive',
        'observation':'Generated fragment read and recovery bindings verified. Implementation responsibility and counterevidence remain unreviewed; this is not a semantic correctness judgment.',
        'fragment_report_sha256':fragment['sha256']})
    assessment = append_action(workspace,run_id,assessment_path,parent_sha256=plan['sha256'],control_root=CONTROL)
    resolved = fresh_status()
    assert resolved['state']=='assessed_unreviewed'
    for name,value in [('selection',selection),('plan',plan['report']),('pending',pending),
                       ('fragment',fragment['report']),('ready',ready),('assessment',assessment['report']),('resolved',resolved)]:
        atomic_write(out/(case_id+'.action-'+name+'.json'),value)
    cycle_rows.append({'case_id':case_id,'proposal_id':proposals[0]['id'],'selection_policy':'first_generated_no_manual_path_hint',
        'status':'assessed_unreviewed','fresh_process_status_checks':3,
        'root_cause_confirmed':False,'allowed_files':[],'required_tests':[]})
    print('generated cycle',case_id,'PASS',flush=True)
atomic_write(out/'generated-cycles.json',{'control_commit':expected,'cases':cycle_rows,
    'semantic_acceptance':False,'independent_labels_consumed':False,'automatic_mutation_authorized':False})
comparison = []
old_root = CONTROL/'evaluation/evidence/0.18.0/clean-7e7b6d1-v4'
for record in records:
    case_id = record['case_id']
    current_path = out/(case_id+'.report.json')
    current = validate_document(CONTROL,current_path,'localization-investigation-v2.schema.json')
    old_path = old_root/(case_id+'.report.json')
    old = json.loads(old_path.read_bytes())
    comparison.append({'case_id':case_id,'cohort':record['cohort'],
        'old_report_sha256':sha(old_path),'new_report_sha256':sha(current_path),
        'input_sha256_equal':old['features']['input_evidence_sha256']==current['features']['input_evidence_sha256'] if 'input_evidence_sha256' in old['features'] else record['input_sha256']==next(c['sha256'] for c in lock['cases'] if c['case_id']==case_id),
        'old_status':old['status'],'new_status':current['status'],
        'old_relation_hits':len(old['relation_evidence']),'new_relation_hits':len(current['relation_evidence']),
        'generated_questions':len(current['budget']['hypothesis_schedule']['query_proposals']),
        'permissions_empty':not current['allowed_files'] and not current['allowed_test_files'] and not current['required_tests'],
        'quality_metrics':'not_evaluated_pending_independent_labels'})
atomic_write(out/'comparison.json',{'control_commit':expected,'comparison_control_commit':'7e7b6d1dda27a39adc2dc17a0e927043a963f69e',
    'original_fifteen':dict(collections.Counter(c['new_status'] for c in comparison if c['cohort']!='auth_transaction_development_extension')),
    'extension':dict(collections.Counter(c['new_status'] for c in comparison if c['cohort']=='auth_transaction_development_extension')),
    'schemas_passed':len(comparison),'cases':comparison,'held_out_claim':False,'quality_metrics_calculated':False})
shutil.copyfile(Path(__file__),out/'replay.py')

for repo in [CONTROL,*repos.values()]:
    assert not git(repo,'status','--porcelain','--untracked-files=all')
assert git(CONTROL,'rev-parse','HEAD') == expected
atomic_write(out/'summary.json',{'control_commit':expected,'input_lock_sha256':sha(source/'input-lock.json'),
    'extension_input_lock_sha256':sha(extension/'input-lock.json'),
    'orchestrator_sha256':sha(Path(__file__)),'mode':'committed_read_only_development_replay',
    'runtime_executed':False,'quality_acceptance':'not_evaluated_pending_independent_labels',
    'held_out_claim':False,'source_worktrees_unchanged':True,'cases':records,
    'outcomes':dict(collections.Counter(r.get('status',r['outcome']) for r in records))})
atomic_write(out/'inventory.json',{'files':[{'path':p.name,'sha256':sha(p),'size_bytes':p.stat().st_size}
    for p in sorted(out.iterdir()) if p.is_file()]})
print('DONE',out,flush=True)

