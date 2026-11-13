"""Record terminal preflight results only. No network, model CLI, source mutation or retries."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PROJECT=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
TEMP=Path(__file__).resolve().parent
OUT=PROJECT/'evaluation/evidence/post-v018/six-arm-20261113-v1'
OUT.mkdir(parents=True,exist_ok=False)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def git(repo,*args):
    p=subprocess.run(['git','-C',str(repo),*args],capture_output=True,text=True,timeout=90)
    return {'command':['git','-C',str(repo),*args],'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
repos={'source_auth':Path('/private/tmp/v018-domain-sources.bsqUS5/doris403'),
       'source41':Path('/private/tmp/v018-source-41-20261111'),'project':PROJECT}
bindings={name:{'head':git(repo,'rev-parse','HEAD'),'status':git(repo,'status','--porcelain=v1')}
          for name,repo in repos.items()}
save('preflight.json',bindings)
cases=[('historical-auth-61631-v1','evaluation/global-investigation-labels-v4/review-requests/2026-11-08-clean-98c83ab-consolidated-v1/inputs/historical-auth-61631-v1.json','08aece47e4d907ccdc59c8713750680231c01d7f2b7a59b827e948a82bc0d42e',['A','B']),
       ('development-68716-41-v1','evaluation/global-investigation-v1/inputs/development-68716-41-v1.yaml','c18d0b231a137b5d58fe50b660ca221be82553d34bb901c493c0d92f28241bda',['B','A']),
       ('development-69490-41-v1','evaluation/global-investigation-v1/inputs/development-69490-41-v1.yaml','d5d60cec0383fd2bbabc788582513f941005cad6a2724a6f4fa641ff5a1467b8',['A','B'])]
inputs=[]
for case_id,path,digest,order in cases:
    actual=sha(PROJECT/path)
    if actual!=digest: raise RuntimeError('Input hash drift: '+case_id)
    inputs.append({'case_id':case_id,'path':path,'sha256':actual,'order':order})
save('inputs.json',{'cases':inputs,'original_inputs_changed':False})
save('runtime-rejection.json',{
    'proposed_runtime':'codex-cli 0.133.0, gpt-6.1-sol, high reasoning, independent ephemeral sessions',
    'launch_command':'PYTHONDONTWRITEBYTECODE=1 .venv/bin/python /private/tmp/post-v018-six-arm.yJwNuX/run_trial.py',
    'launch_result':'Rejected before process creation by permission review',
    'reason':'Model CLI would send frozen source content to an external model API. Read-only trial authorization does not explicitly authorize this outbound data transfer.',
    'process_started':False,'model_sessions_started':0,'source_sent_to_child_model':False,
    'workaround_or_indirect_execution_attempted':False,
    'required_direction':'Explicit data-processing authorization for selected model endpoint and source scope, or an independently approved local-only runtime. No backend substitution/retry in this trial.'})
arms=[]
for case_id,path,digest,order in cases:
    for arm in order:
        source_block='auth-' in case_id
        arms.append({'case_id':case_id,'arm':arm,
          'terminal_status':'source_baseline_unbound' if source_block else 'external_model_permission_blocked',
          'session_started':False,'runtime_attempted':False,'session_wall_seconds':0,
          'model_source_bytes':0,'human_interventions':None,
          'reason':'Exact source Git HEAD unavailable; no repair/substitution' if source_block else 'CLI/API process creation rejected; no alternative execution',
          'utility_comparable':False,'semantic_correctness':'not_evaluated'})
decision={'format':'bounded-usability-trial-terminal/v1',
    'started_at':'2026-11-13T03:31:11+00:00','finished_at':datetime.now(timezone.utc).isoformat(),
    'control_commits':{'A':'2745a48610d5e9d015c7dd817ddb0b26aea3e095','B':'4b13e25f6681be26e12feceb1a50e2b119a14f29'},
    'trial_control_commit':'b5123c871fa0514ec6833249d6f3e2f152a3d0b3',
    'planned_arms':6,'terminal_arms':6,'sessions_started':0,'completed_model_arms':0,
    'preflight_source_blocked_arms':2,'permission_blocked_arms':4,'arms':arms,
    'utility_metrics':None,'quality_metrics':None,'quality_status':'not_evaluated',
    'decision':'do_not_initiate_productization_from_this_trial',
    'reason':'No six-arm cost/evidence comparison exists; do not infer product success or failure from infrastructure/permission refusal.',
    'next_default':'Maintain stable 0.17.0; no automatic trial retry, feature expansion or release.',
    'original_v018_no_release_decision_unchanged':True,'original_thresholds_changed':False,
    'retry_count':0,'new_cases':0,'new_parser_or_relation_features':0,'new_review_forms':0,
    'doris_source_modified':False,'services_run':False,'candidate_generated_or_applied':False,
    'new_manifest_authority':False,'new_approvals':False,'version_bumped':False,
    'push_tag_release_performed':False,'model_source_bytes':0,
    'runtime_failure_not_product_regression':True}
save('decision.json',decision)
for name in ['run_trial.py','observe.py','record_blocked.py']:
    (OUT/name).write_bytes((TEMP/name).read_bytes())
save('inventory.json',{'files':[{'path':str(p.relative_to(OUT)),'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(OUT.rglob('*')) if p.is_file()]})
print(json.dumps({'evidence':str(OUT),'inventory_sha256':sha(OUT/'inventory.json'),'decision':decision['decision'],'terminal_arms':6,'sessions_started':0},ensure_ascii=False))
