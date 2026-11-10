"""Preserve a dirty-control development attempt without relabelling acceptance."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

root=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base=Path(__file__).resolve().parent
output=root/'evaluation/evidence/0.18.0/written-call-helper-development-v1'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_bytes())
def write(path,value):
    with path.open('x') as handle: json.dump(value,handle,ensure_ascii=False,indent=2);handle.write('\n')
summary=load(base/'investigation/summary.json')
assert not summary['control_clean_before_and_after'] and len(summary['cases'])==20
for path,digest in summary['implementation_sha256'].items(): assert sha(root/path)==digest,path
output.mkdir(exist_ok=False)
shutil.copytree(base/'investigation',output/'investigation')
shutil.copytree(base/'quality-gaps',output/'quality-gaps')
(output/'implementation').mkdir(); (output/'orchestration').mkdir(); (output/'index-audit').mkdir()
paths=['cirrodata_skills/'+name for name in ('java_call_arity.py','java_local_calls.py','java_entry_navigation.py',
    'business_navigation.py','helper_assertion_navigation.py','test_helper_clues.py','localization_investigation.py')]
paths += ['tests/'+name for name in ('test_written_call_navigation.py','test_helper_assertion_navigation.py','test_java_local_calls.py')]
for name in paths:
    path=output/'implementation'/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,path)
for name in ('adaptation.json','launch-development.py','development-operator.py','audit-quality-gaps.py','freeze-development.py',
             'investigation.log','quality-gaps.log','full-tests-first.log','java-regression.log','static-gates.log','compileall.log',
             'index-e909629.log','index-4a9956e.log'):
    shutil.copyfile(base/name,output/'orchestration'/name)
for name in ('v018-written-call-first.log','v018-helper-assertion-first.log','v018-java-count-regression-first.log'):
    shutil.copyfile(Path('/private/tmp')/name,output/'orchestration'/name)
for name in ('e909629','4a9956e'):shutil.copyfile(base/('index-'+name)/'summary.json',output/'index-audit'/('index-'+name+'-summary.json'))
changes=[]
old=root/'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/investigation/reports'
for row in summary['cases']:
    cid=row['case_id'];before=load(old/(cid+'.report.json'));after=load(base/'investigation/reports'/(cid+'.report.json'))
    a=[r['path'] for r in before['files']];b=[r['path'] for r in after['files']]
    changes.append({'case_id':cid,'input_sha256':row['input_sha256'],'paths_order_same':a==b,
        'source_bytes_before':before['budget']['inspected_bytes'],'source_bytes_after':after['budget']['inspected_bytes'],
        'added_paths':sorted(set(b)-set(a)),'removed_paths':sorted(set(a)-set(b)),
        'quality_judgment':'not_inferred'})
write(output/'comparison.json',{'cases':changes,'classification':'development_differences_not_quality_approval'})
write(output/'binding.json',{'control_base_commit':summary['control_commit'],'control_dirty':True,
    'classification':'development_only_not_clean_acceptance','tests_passed':1013,
    'frozen_attempts':20,'newly_rebuilt_auth_indexes':2,'new_human_approvals':0,
    'retained_source_labels_reverified_not_new_arm_count':12,'new_arm_metrics_calculated':False,
    'quality_status':'blocked','source_roles_require_resigning':False,'manifest_authorization_added':False,
    'candidate_generated_or_applied':False,'doris_modified_or_run':False,'release_ready':False,
    'known_new_context_change':'historical-auth-67345-v1: DdlException replaces required Auth companion; not a non-regression pass',
    'safety_counterexample_found_after_run':'return helper(query) { qt_value(query) } was incorrectly parsed as a declaration; retain this attempt before fixing'})
members=[{'path':str(p.relative_to(output)),'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]
write(output/'inventory.json',{'format':'written-call-helper-development/v1','files':members})
print(len(members),sha(output/'inventory.json'))
