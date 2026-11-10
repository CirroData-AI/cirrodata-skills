"""Freeze a corrected development attempt; keep the first attempt immutable."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

root=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base=Path(__file__).resolve().parent
first=root/'evaluation/evidence/0.18.0/written-call-helper-development-v1'
output=root/'evaluation/evidence/0.18.0/written-call-helper-development-v2'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_bytes())
def write(path,data):
    with path.open('x') as handle:json.dump(data,handle,ensure_ascii=False,indent=2);handle.write('\n')
for packet in (first,root/'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1'):
    for row in load(packet/'inventory.json')['files']:
        path=packet/row['path'];assert path.stat().st_size==row['size_bytes'] and sha(path)==row['sha256']
summary=load(base/'investigation/summary.json')
assert not summary['control_clean_before_and_after'] and len(summary['cases'])==20
for path,digest in summary['implementation_sha256'].items():assert sha(root/path)==digest,path
tests=(base/'full-tests.log').read_text()
assert re.search(r'^Ran 1013 tests in [0-9.]+s$',tests,re.M) and re.search(r'^OK$',tests,re.M)
quality=load(base/'quality-gaps/new-arm-gap-audit.json')
assert quality['reused_source_fact_labels']==12 and not quality['quality_metrics_calculated']
assert load(base/'safety-regression.json')['after'][1] is None
assert not subprocess.check_output(['git','-C',str(root),'diff','HEAD','--','scripts','schemas','knowledge-map','Makefile','VERSION','evaluation/global-investigation-labels-v4'])
output.mkdir(exist_ok=False)
for name in ('investigation','quality-gaps','assisted-helper-boundaries-v2'):
    shutil.copytree(base/name,output/name)
shutil.copytree(first/'index-audit',output/'index-audit')
shutil.copytree(first/'implementation',output/'implementation')
for path in (output/'implementation').rglob('*'):
    if path.is_file():shutil.copyfile(root/path.relative_to(output/'implementation'),path)
(output/'orchestration').mkdir()
for path in base.iterdir():
    if path.is_file():shutil.copyfile(path,output/'orchestration'/path.name)
changes=[]
old=root/'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/investigation/reports'
for row in summary['cases']:
    cid=row['case_id'];before=load(old/(cid+'.report.json'));after=load(base/'investigation/reports'/(cid+'.report.json'))
    earlier=load(first/'investigation/reports'/(cid+'.report.json'))
    a=[r['path'] for r in before['files']];b=[r['path'] for r in after['files']]
    assert [r['path'] for r in earlier['files']]==b
    assert earlier['budget']['inspected_bytes']==after['budget']['inspected_bytes']
    assert not after['allowed_files'] and not after['required_tests'] and not after['allowed_test_files']
    changes.append({'case_id':cid,'input_sha256':row['input_sha256'],'paths_order_same_as_formal_base':a==b,
        'source_bytes_before':before['budget']['inspected_bytes'],'source_bytes_after':after['budget']['inspected_bytes'],
        'added_paths':sorted(set(b)-set(a)),'removed_paths':sorted(set(a)-set(b)),
        'paths_and_cost_same_as_development_v1':True,'quality_judgment':'not_inferred'})
write(output/'comparison.json',{'cases':changes,'classification':'development_differences_not_quality_approval'})
write(output/'binding.json',{'control_base_commit':summary['control_commit'],'control_dirty':True,
    'classification':'corrected_development_not_clean_acceptance','tests_passed':1013,
    'frozen_attempts':20,'auth_indexes_reused_from_this_batch_v1_rebuilds':2,
    'old_index_auth_controls_claimed_as_new_capability':False,
    'v1_inventory_sha256':sha(first/'inventory.json'),'v1_preserved':True,
    'safety_counterexample_rejected':True,'all_twenty_paths_and_costs_same_as_v1':True,
    'known_non_regression_failure':'Auth necessary companion replaced by DdlException in historical-auth-67345-v1',
    'retained_source_labels_reverified_not_new_arm_count':12,'new_human_approvals':0,
    'source_roles_require_resigning':False,'new_arm_metrics_calculated':False,'quality_status':'blocked',
    'manifest_authorization_added':False,'candidate_generated_or_applied':False,
    'doris_modified_or_run':False,'release_ready':False})
members=[{'path':str(p.relative_to(output)),'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]
write(output/'inventory.json',{'format':'written-call-helper-development/v2','files':members})
print(len(members),sha(output/'inventory.json'))
