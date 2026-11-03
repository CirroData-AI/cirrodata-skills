import hashlib
import json
import shutil
import sys
from pathlib import Path
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from scripts.validate_artifact_contract import validate_path
source = BASE/'evidence'
old = ROOT/'evaluation/evidence/0.18.0/clean-a4e2b9e-v2'
summary = json.loads((source/'summary.json').read_bytes())
assert summary['control_is_clean'] is False
assert summary['mode'] == 'uncommitted_read_only_development_replay'
assert len(summary['cases']) == 15
rows = []
for case in summary['cases']:
    assert case['outcome'] == 'report_produced'
    path = source/(case['case_id']+'.report.json')
    assert validate_path(path,ROOT/'schemas')['status']=='pass'
    new_report = json.loads(path.read_bytes())
    old_report = json.loads((old/path.name).read_bytes())
    assert not new_report['allowed_files'] and not new_report['allowed_test_files']
    assert not new_report['required_tests'] and not new_report['automatic_mutation_authorized']
    rows.append({'case_id':case['case_id'],'old_status':old_report['status'],'new_status':new_report['status'],
        'old_direct_terms':old_report['problem_features']['direct_terms'],
        'new_direct_terms':new_report['problem_features']['direct_terms'],
        'old_paths':[f['path'] for f in old_report['files']],
        'new_paths':[f['path'] for f in new_report['files']],
        'correctness':'not_evaluated'})
target = ROOT/'evaluation/evidence/0.18.0/followup-development-v3'
shutil.copytree(source,target)
for name in ('replay.py','replay.log','archive.py'):
    shutil.copyfile(BASE/name,target/name)
(target/'comparison.json').write_text(json.dumps({'mode':'development_only','rows':rows,
    'clean_control_acceptance':False,'independent_labels_approved':0,'held_out_claim':False},indent=2)+'\n')
(target/'provenance.json').write_text(json.dumps({'files':[{'path':p.name,
    'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size}
    for p in sorted(target.iterdir()) if p.is_file()]},indent=2)+'\n')
print(json.dumps({'outcomes':summary['outcomes'],'changed_cases':[r['case_id'] for r in rows
    if r['old_status']!=r['new_status'] or r['old_direct_terms']!=r['new_direct_terms'] or r['old_paths']!=r['new_paths']]},indent=2))
