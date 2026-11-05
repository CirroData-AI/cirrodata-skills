import collections
import os
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

CONTROL = Path('/private/tmp/v018-clean-members.j25zW5/control')
BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(CONTROL))
os.environ['CIRRODATA_SKILLS_ROOT']=str(CONTROL)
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
input_source_root = CONTROL/'evaluation/global-investigation-v1'
lock = json.loads((input_source_root/'input-lock.json').read_bytes())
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
    input_source = extension if case.get('cohort') == 'auth_transaction_development_extension' else input_source_root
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
             'investigation-status','--workspace',str(workspace),'--run-id',run_id,
             '--source-report',str(source),'--source-sha256',sha(source)],cwd=CONTROL))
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
    feedback=resolved['hypothesis_feedback']
    assert not feedback['allowed_files'] and not feedback['required_tests'] and not feedback['automatic_selection']
    assert not any(q['proposal_id']==proposals[0]['id'] for q in feedback['next_questions'])
    remaining_same_group={q['id'] for q in proposals[1:] if q['hypothesis_id']==proposals[0]['hypothesis_id']}
    assert remaining_same_group <= {q['proposal_id'] for q in feedback['next_questions']}
    own=next(h for h in feedback['hypotheses'] if h['hypothesis_id']==proposals[0]['hypothesis_id'])
    assert own['feedback_state']=='insufficient_evidence' and own['counts']['inconclusive']==1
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
old_root = CONTROL/'evaluation/evidence/0.18.0/clean-e1687df-v1/investigation'
for record in records:
    case_id=record['case_id'];current_path=out/(case_id+'.report.json');old_path=old_root/current_path.name
    current=validate_document(CONTROL,current_path,'localization-investigation-v2.schema.json')
    old=validate_document(CONTROL,old_path,'localization-investigation-v2.schema.json')
    contract=json.loads((out/(case_id+'.contract.json')).read_bytes())
    old_contract=json.loads((old_root/(case_id+'.contract.json')).read_bytes())
    assert contract['evidence'][0]['sha256']==old_contract['evidence'][0]['sha256']==record['input_sha256']
    assert contract['query']==old_contract['query']
    assert current['baseline_commit']==old['baseline_commit']==record['baseline_commit']
    for key in ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes'):
        assert current['budget'][key]==old['budget'][key],(case_id,key)
    comparison.append({'case_id':case_id,'cohort':record['cohort'],
        'old_report_sha256':sha(old_path),'new_report_sha256':sha(current_path),
        'frozen_input_equal':True,'query_equal':True,'baseline_equal':True,'initial_budget_limits_equal':True,
        'old_status':old['status'],'new_status':current['status'],
        'old_relation_hits':len(old['relation_evidence']),'new_relation_hits':len(current['relation_evidence']),
        'generated_questions':len(current['budget']['hypothesis_schedule']['query_proposals']),
        'added_display_paths':sorted({f['path'] for f in current['files']}-{f['path'] for f in old['files']}),
        'removed_display_paths':sorted({f['path'] for f in old['files']}-{f['path'] for f in current['files']}),
        'permissions_empty':not current['allowed_files'] and not current['allowed_test_files'] and not current['required_tests'],
        'quality_metrics':'not_evaluated_independent_label_consumption_pending'})
atomic_write(out/'comparison.json',{'control_commit':expected,
    'comparison_control_commit':'e1687df6831ae62c56c1058acbdd302693182251',
    'original_fifteen':dict(collections.Counter(c['new_status'] for c in comparison if c['cohort']!='auth_transaction_development_extension')),
    'extension':dict(collections.Counter(c['new_status'] for c in comparison if c['cohort']=='auth_transaction_development_extension')),
    'schemas_passed':len(comparison),'cases':comparison,'held_out_claim':False,'quality_metrics_calculated':False})
shutil.copyfile(Path(__file__),out/'replay.py')

for repo in [CONTROL,*repos.values()]:
    assert not git(repo,'status','--porcelain','--untracked-files=all')
assert git(CONTROL,'rev-parse','HEAD') == expected
atomic_write(out/'summary.json',{'control_commit':expected,'input_lock_sha256':sha(input_source_root/'input-lock.json'),
    'extension_input_lock_sha256':sha(extension/'input-lock.json'),
    'orchestrator_sha256':sha(Path(__file__)),'mode':'committed_read_only_development_replay',
    'runtime_executed':False,'quality_acceptance':'not_evaluated_pending_independent_labels',
    'held_out_claim':False,'source_worktrees_unchanged':True,'cases':records,
    'outcomes':dict(collections.Counter(r.get('status',r['outcome']) for r in records))})
atomic_write(out/'inventory.json',{'files':[{'path':p.name,'sha256':sha(p),'size_bytes':p.stat().st_size}
    for p in sorted(out.iterdir()) if p.is_file()]})
print('DONE',out,flush=True)
