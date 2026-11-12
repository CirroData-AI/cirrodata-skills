"""Freeze exact clean-control replay and actual strict new-arm quality results."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE=Path(__file__).resolve().parent
COMMIT='426eb36892fd03bf72ddc6017571f53ea14e28ee'
OUT=ROOT/'evaluation/evidence/0.18.0/clean-426eb36-type-helper-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args])
def write(p,v):
    with p.open('x') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
assert git('rev-parse','HEAD').decode().strip()==COMMIT
assert not git('status','--porcelain','--untracked-files=all')
log=(BASE/'full-tests.log').read_text()
assert re.search(r'^Ran 1038 tests in [0-9.]+s$',log,re.M) and re.search(r'^OK$',log,re.M)
for name in ('typed-user-helper-development-v1','inspected-user-helper-development-v1'):
    folder=ROOT/'evaluation/evidence/0.18.0'/name
    for row in load(folder/'inventory.json')['files']:
        p=folder/row['path'];assert p.stat().st_size==row['size_bytes'] and sha(p)==row['sha256']
summary=load(BASE/'investigation/summary.json')
assert summary['control_commit']==COMMIT and summary['control_clean_before_and_after']
assert len(summary['cases'])==20 and not summary['labels_consumed_by_predictor']
comparisons=[]
for row in summary['cases']:
    name=row['case_id']+'.report.json'
    before=load(ROOT/'evaluation/evidence/0.18.0/clean-77cf252-written-helper-v1/investigation/reports'/name)
    after=load(BASE/'investigation/reports'/name)
    development=load(ROOT/'evaluation/evidence/0.18.0/inspected-user-helper-development-v1/replay/reports'/name)
    paths=lambda r:[x['path'] for x in r['files']]
    assert paths(after)==paths(development) and after['budget']['inspected_bytes']==development['budget']['inspected_bytes']
    assert after['allowed_files']==after['allowed_test_files']==after['required_tests']==[]
    assert not after['automatic_mutation_authorized']
    assert after['budget']['inspected_bytes']<=262144 and after['budget']['total_search_probes']<=12
    assert after['budget']['deferred_written_dependencies']['metadata_tree_lookups']+after['budget']['deferred_indexed_operations']['metadata_tree_lookups']<=8
    comparisons.append({'case_id':row['case_id'],'input_sha256':row['input_sha256'],
        'new_report_sha256':sha(BASE/'investigation/reports'/name),
        'path_order_same_as_77cf252':paths(before)==paths(after),
        'source_bytes_77cf252':before['budget']['inspected_bytes'],
        'source_bytes_current':after['budget']['inspected_bytes'],
        'same_paths_and_cost_as_preserved_development':True})
for kind,name in (('helper','generated-helper-action'),('throw','generated-thrown-action'),('typed','generated-typed-action')):
    binding=load(BASE/(kind+'-action-binding.json'))
    assert binding['control_commit']==COMMIT and binding['control_clean_before_and_after']
    action=load(BASE/'investigation'/name/'summary.json')
    assert action['interpretation']=='inconclusive' and action['repeat_source_bytes']==0
    assert action['initial_prediction_preserved'] and not action['permissions']
nonreg=load(BASE/'non-regression/evidence/summary.json')
assert nonreg['control_commit']==COMMIT and nonreg['rows']==6
quality=load(BASE/'quality/quality.json')
assert quality['attempt_denominator']==20
assert quality['status'] in ('blocked','passed')
indexes=load(BASE/'index-audit.json')
assert indexes['control_commit']==COMMIT and indexes['index_rebuilds']==0 and len(indexes['reused_bound_indexes'])==6
assert not git('diff','--exit-code','77cf252',COMMIT,'--','schemas','knowledge-map','Makefile','VERSION',
    'evaluation/global-investigation-labels-v4','evaluation/global-investigation-v1/thresholds-v1.json')
OUT.mkdir(exist_ok=False)
for name in ('investigation','quality','index-audit'):shutil.copytree(BASE/name,OUT/name)
nonreg_out=OUT/'non-regression';nonreg_out.mkdir()
shutil.copytree(BASE/'non-regression/evidence',nonreg_out/'evidence')
for name in ('replay.py','adaptation.json'):shutil.copyfile(BASE/'non-regression'/name,nonreg_out/name)
for name in ('inputs','predictions','runs'):
    shutil.copytree(BASE/'non-regression/nine-case-workspace'/name,nonreg_out/'nine-case-workspace'/name)
shutil.copyfile(BASE/'non-regression/nine-case-workspace/repo-index/summary.json',nonreg_out/'nine-case-index-summary.json')
orchestration=OUT/'orchestration';orchestration.mkdir()
for p in BASE.iterdir():
    if p.is_file():shutil.copyfile(p,orchestration/p.name)
names=['cirrodata_skills/'+name+'.py' for name in ('java_written_types','java_entry_navigation','business_navigation',
    'deferred_source_navigation','helper_call_evidence','test_helper_clues','localization_investigation')]
names+=['tests/'+name+'.py' for name in ('test_inspected_dependency_reuse','test_typed_user_navigation',
    'test_complex_helper_evidence','test_test_helper_clues')]
for name in names:
    p=OUT/'implementation'/name;p.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/name,p);assert p.read_bytes()==git('show',COMMIT+':'+name)
write(OUT/'comparison.json',{'cases':comparisons,'classification':'same_input_engineering_not_quality_approval'})
write(OUT/'binding.json',{'control_commit':COMMIT,'control_clean_during_execution':True,
    'tests':1038,'investigations':20,'bound_indexes_reused':6,'indexes_rebuilt':0,
    'fresh_explicit_assisted_reads':3,'read_interpretations':'inconclusive','repeat_source_bytes':0,
    'existing_real_recovery_evidence_reused_not_rerun':True,
    'recovery_engine_unchanged_since':'c2e0471',
    'nine_case_repository_comparison':load(BASE/'non-regression/evidence/nine-case-comparison.json')['status'],
    'six_cross_branch_selection_comparisons':nonreg['status'],
    'historical_cloud_blocker_accuracy':load(BASE/'non-regression/evidence/nine-case-evaluation.json')['metrics']['blocker_accuracy'],
    'actual_new_arm_scored_cases':quality['scored_autonomous_cases'],
    'structured_source_labels_verified':quality['structured_labels_verified'],
    'quality_status':quality['status'],'overall_quality_metrics_calculated':quality['quality_metrics_calculated'],
    'old_source_approvals_reused':True,'new_human_approvals':0,'thresholds_changed':False,
    'old_predictions_or_development_packets_relabelled':False,'manifest_authorization_added':False,
    'candidate_generated_or_applied':False,'doris_modified_or_run':False,
    'new_held_out_claim':False,'release_ready':False})
members=[{'path':str(p.relative_to(OUT)),'size_bytes':p.stat().st_size,'sha256':sha(p)}
         for p in sorted(OUT.rglob('*')) if p.is_file()]
write(OUT/'inventory.json',{'format':'clean-type-helper-evidence/v1','files':members})
print(len(members),sha(OUT/'inventory.json'),flush=True)
