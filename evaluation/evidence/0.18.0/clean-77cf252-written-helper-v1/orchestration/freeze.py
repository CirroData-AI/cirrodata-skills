"""Freeze separate clean engineering and strict blocked paired-quality results."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

root=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base=Path(__file__).resolve().parent
commit='77cf252639d0323d8eb0ea1e47d7c9c0ea8ac15d'
output=root/'evaluation/evidence/0.18.0/clean-77cf252-written-helper-v1'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_bytes())
def write(path,data):
 with path.open('x') as handle:json.dump(data,handle,ensure_ascii=False,indent=2);handle.write('\n')
def git(*args):return subprocess.check_output(['git','-C',str(root),*args])
assert git('rev-parse','HEAD').decode().strip()==commit and not git('status','--porcelain','--untracked-files=all')
log=(base/'full-tests.log').read_text()
assert re.search(r'^Ran 1015 tests in 289.395s$',log,re.M) and re.search(r'^OK$',log,re.M)
for name in ('written-call-helper-development-v1','written-call-helper-development-v2','written-call-helper-development-v3'):
 packet=root/'evaluation/evidence/0.18.0'/name
 for row in load(packet/'inventory.json')['files']:
  f=packet/row['path'];assert f.stat().st_size==row['size_bytes'] and sha(f)==row['sha256']
summary=load(base/'investigation/summary.json')
assert summary['control_commit']==commit and summary['control_clean_before_and_after'] and len(summary['cases'])==20
assert not summary['labels_consumed_by_predictor']
comparisons=[]
for row in summary['cases']:
 name=row['case_id']+'.report.json'
 development=load(root/'evaluation/evidence/0.18.0/written-call-helper-development-v3/investigation/reports'/name)
 before=load(root/'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/investigation/reports'/name)
 after=load(base/'investigation/reports'/name)
 paths=lambda value:[r['path'] for r in value['files']]
 assert paths(development)==paths(after) and development['budget']['inspected_bytes']==after['budget']['inspected_bytes']
 assert not after['allowed_files'] and not after['allowed_test_files'] and not after['required_tests']
 assert after['budget']['inspected_bytes']<=262144 and after['budget']['total_search_probes']<=12
 assert after['budget']['deferred_written_dependencies']['metadata_tree_lookups']+after['budget']['deferred_indexed_operations']['metadata_tree_lookups']<=8
 comparisons.append({'case_id':row['case_id'],'input_sha256':row['input_sha256'],
     'new_report_sha256':sha(base/'investigation/reports'/name),'same_paths_and_cost_as_development_v3':True,
     'paths_order_same_as_facd795':paths(before)==paths(after),
     'source_bytes_facd795':before['budget']['inspected_bytes'],'source_bytes_current':after['budget']['inspected_bytes'],
     'added_paths':sorted(set(paths(after))-set(paths(before))),'removed_paths':sorted(set(paths(before))-set(paths(after)))})
for kind,name in (('helper','generated-helper-action'),('throw','generated-thrown-action')):
 binding=load(base/(kind+'-action-binding.json'));assert binding['control_commit']==commit and binding['control_clean_before_and_after']
 action=load(base/'investigation'/name/'summary.json')
 assert action['interpretation']=='inconclusive' and action['initial_prediction_preserved'] and not action['permissions']
 assert action['repeat_source_bytes']==0 and action['repeat_cache_bytes']==action['physical_second_stage_source_bytes']
nonreg=load(base/'non-regression/evidence/summary.json')
assert nonreg['control_commit']==commit and nonreg['status']=='passed' and nonreg['rows']==6
assert load(base/'non-regression/evidence/nine-case-comparison.json')['status']=='passed'
assert load(base/'non-regression/evidence/nine-case-evaluation.json')['metrics']['blocker_accuracy']==0.888889
launches=load(base/'index-launches.json');assert launches['control_commit']==commit and len(launches['rebuilds'])==5
for row in launches['rebuilds']:
 index=Path(row['index']);binding=load(index/'summary.json')['repository_binding']
 assert binding['producer_version']=='2026-11-09-v2.28-navigation-only-declarations'
 for name,digest in binding['index_files_sha256'].items():assert sha(index/name)==digest
quality=load(base/'quality/quality.json')
assert quality['status']=='blocked' and quality['attempt_denominator']==20 and quality['structured_labels_verified']==12
assert quality['scored_autonomous_cases']==3 and not quality['quality_metrics_calculated'] and not quality['release_ready']
assert all(row['candidate']['complete_responsibility_hit'] for row in quality['cases'] if row['candidate'] is not None)
unchanged=['schemas','knowledge-map','Makefile','VERSION','evaluation/global-investigation-labels-v4',
           'evaluation/global-investigation-v1/thresholds-v1.json']
assert not git('diff','--exit-code','3fd4f01',commit,'--',*unchanged)
output.mkdir(exist_ok=False)
for name in ('investigation','quality'):shutil.copytree(base/name,output/name)
nonreg_out=output/'non-regression';nonreg_out.mkdir()
shutil.copytree(base/'non-regression/evidence',nonreg_out/'evidence')
for name in ('replay.py','adaptation.json'):shutil.copyfile(base/'non-regression'/name,nonreg_out/name)
for name in ('inputs','predictions','runs'):
 shutil.copytree(base/'non-regression/nine-case-workspace'/name,nonreg_out/'nine-case-workspace'/name)
shutil.copyfile(base/'non-regression/nine-case-workspace/repo-index/summary.json',nonreg_out/'nine-case-index-summary.json')
(output/'index-audit').mkdir()
for row in launches['rebuilds']:
 index=Path(row['index']);shutil.copyfile(index/'summary.json',output/'index-audit'/(index.name+'-summary.json'))
(output/'orchestration').mkdir()
for path in base.iterdir():
 if path.is_file():shutil.copyfile(path,output/'orchestration'/path.name)
shutil.copyfile(Path('/private/tmp/v018-written-helper-precommit-review.log'),output/'orchestration/precommit-review.log')
implementation=output/'implementation'
names=['cirrodata_skills/'+name for name in ('business_navigation.py','deferred_source_navigation.py','java_entry_navigation.py',
    'java_local_calls.py','localization_investigation.py','test_helper_clues.py','helper_assertion_navigation.py','java_call_arity.py')]
names+=['tests/'+name for name in ('test_java_local_calls.py','test_helper_assertion_navigation.py','test_written_call_navigation.py')]
for name in names:
 path=implementation/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,path)
 assert path.read_bytes()==git('show',commit+':'+name)
write(output/'comparison.json',{'cases':comparisons,'classification':'same_input_engineering_comparison_not_accuracy_approval'})
write(output/'binding.json',{'control_commit':commit,'control_clean_during_execution':True,
    'classification':'clean_engineering_and_strict_blocked_new_arm_quality','tests':1015,
    'fresh_indexes':5,'investigations':20,'fresh_index_investigations':19,'retained_storage_index_control':1,
    'explicit_assisted_actions':2,'both_interpretations':'inconclusive','repeat_source_bytes':0,
    'nine_case_comparator':'passed','historical_cloud_blocker_accuracy':'8/9',
    'six_selection_comparisons':'passed_core_diagnostics_companions_cost',
    'investigation_differences_from_facd795_retained':True,'development_packets_relabelled':False,
    'actual_new_arm_scored_cases':3,'retained_old_arm_five_count_reused_as_new':False,
    'overall_quality_metrics_calculated':False,'quality_status':'blocked','new_human_approvals':0,
    'old_approved_source_roles_require_resigning':False,'thresholds_changed':False,
    'manifest_authorization_added':False,'candidate_generated_or_applied':False,
    'doris_modified_committed_or_run':False,'release_ready':False,'new_held_out_claim':False})
members=[{'path':str(p.relative_to(output)),'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]
write(output/'inventory.json',{'format':'clean-written-helper-evidence/v1','files':members})
print(len(members),sha(output/'inventory.json'),flush=True)
