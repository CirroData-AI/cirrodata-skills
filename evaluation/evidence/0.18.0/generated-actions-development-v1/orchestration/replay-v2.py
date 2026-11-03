import hashlib,json,shutil,subprocess,sys,time
from pathlib import Path

CONTROL=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(CONTROL))
import yaml
from cirrodata_skills.repair_cycle_bootstrap import create_contract,atomic_write
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action
from cirrodata_skills.investigation_session import inspect_next
from scripts.build_repo_index import build_index

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def fingerprint():
    paths=[p for folder in ('cirrodata_skills','schemas','scripts') for p in (CONTROL/folder).rglob('*')
           if p.is_file() and p.suffix in ('.py','.json','.yaml')]
    return hashlib.sha256(json.dumps([(str(p.relative_to(CONTROL)),sha(p)) for p in sorted(paths)]).encode()).hexdigest()

source_fingerprint=fingerprint()
repo=Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31')
baseline='7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain')
out=BASE/'evidence';out.mkdir()
workspace=BASE/'workspace'
index=BASE/'index'
print('build exact 3.1 relation index',flush=True)
index_result=build_index(repo,index,512,False,[],True)
atomic_write(out/'index-binding.json',index_result['repository_binding'])
inputs=CONTROL/'evaluation/global-investigation-v1'
lock=json.loads((inputs/'input-lock.json').read_bytes())
cases=[c for c in lock['cases'] if c['case_id'] in {
    'issue-51008-distribution-column-length','issue-51168-create-view-analysis',
    'issue-51188-mysql-local-infile','issue-66419-mysql-load-reserved-identifier'}]
assert len(cases)==4
records=[]
for case in cases:
    case_id=case['case_id'];run_id='v018-generated-'+case_id
    raw=(inputs/case['input']).read_bytes();assert hashlib.sha256(raw).hexdigest()==case['sha256']
    target=workspace/'inputs'/run_id/'input.yaml';target.parent.mkdir(parents=True)
    target.write_bytes(raw)
    contract=create_contract(workspace_value=str(workspace),run_id=run_id,repo_value=str(repo),base_ref=baseline,
        query=yaml.safe_load(raw)['description'],evidence_values=[str(target)],control_root_value=str(CONTROL))
    report=investigate_run(workspace,run_id,relation_index=index,control_root=CONTROL)
    atomic_write(out/(case_id+'.investigation.json'),report)
    source=target.parent/'investigation.json';atomic_write(source,report)
    questions=report['budget']['hypothesis_schedule']['query_proposals']
    record={'case_id':case_id,'input_sha256':case['sha256'],'status':report['status'],
            'question_count':len(questions),'root_cause_confirmed':False,'independent_label_consumed':False}
    if not questions:
        record['cycle_status']='no_generated_question';records.append(record);continue
    question=questions[0]
    selected=prepare_proposal(workspace,run_id,source,sha(source),question['id'],control_root=CONTROL)
    planned=append_action(workspace,run_id,Path(selected['action_request']),control_root=CONTROL)
    atomic_write(out/(case_id+'.plan.json'),planned['report'])
    def fresh_status():
        return json.loads(subprocess.check_output([sys.executable,'-m','cirrodata_skills.cli','replay','investigation-status',
            '--workspace',str(workspace),'--run-id',run_id],cwd=CONTROL))
    pending=fresh_status();assert pending['next_step']['step']=='read_pending_fragments'
    observed=inspect_next(workspace,run_id,Path(selected['fragment_request']),control_root=CONTROL)
    ready=fresh_status();assert ready['next_step']['step']=='assess_existing_fragments'
    assessment=target.parent/'assessment.json'
    atomic_write(assessment,{'outcome':'inconclusive',
        'observation':'The generated bounded fragment was read. This development run validates request/recovery linkage only; implementation responsibility, competing paths and counterevidence remain unreviewed.',
        'fragment_report_sha256':observed['sha256']})
    resolved=append_action(workspace,run_id,assessment,parent_sha256=planned['sha256'],control_root=CONTROL)
    state=fresh_status();assert state['state']=='assessed_unreviewed'
    for key,value in [('pending',pending),('ready',ready),('resolved',state),('fragment',observed['report']),
                      ('assessment',resolved['report']),('selected',selected)]:
        atomic_write(out/(case_id+'.'+key+'.json'),value)
    assert state['allowed_files']==[] and not state['automatic_mutation_authorized']
    assert report['allowed_files']==[] and report['required_tests']==[]
    record.update(cycle_status='assessed_unreviewed',selected_question_id=question['id'],
        selection_policy='first_generated_question_no_manual_path_hint',
        git_read_bytes=observed['report']['round_read_bytes'],
        fresh_process_status_checks=3,allowed_files=[],required_tests=[])
    records.append(record)
    print(case_id,record['status'],len(questions),record['cycle_status'],flush=True)
assert fingerprint()==source_fingerprint and not git(repo,'status','--porcelain')
atomic_write(out/'summary.json',{'mode':'uncommitted_development_generated_action_recovery',
    'control_head':git(CONTROL,'rev-parse','HEAD'),'source_fingerprint_sha256':source_fingerprint,
    'orchestrator_sha256':sha(Path(__file__)),'baseline_commit':baseline,
    'independent_labels_consumed':False,'quality_metrics_calculated':False,'runtime_executed':False,
    'source_worktree_unchanged':True,'cases':records})
atomic_write(out/'inventory.json',{'files':[{'path':p.name,'sha256':sha(p),'size_bytes':p.stat().st_size}
    for p in sorted(out.iterdir()) if p.is_file()]})
print('DONE',out,flush=True)

