"""Diagnostic replay of one already-seen case, using unchanged rejected code."""
import hashlib,inspect,json,os,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
candidate=json.loads((HERE.parent/'candidate-1/candidate.json').read_text());control=Path(candidate['control'])
sys.path.insert(0,str(control));os.environ['CIRRODATA_SKILLS_ROOT']=str(control)
from cirrodata_skills.repair_cycle_bootstrap import create_contract
import cirrodata_skills.localization_investigation as engine
import yaml
lock=json.loads((HERE.parent/'input-lock.json').read_text())
row=next(r for r in lock['cases'] if r['case_id']=='issue-51168-create-view-analysis')
indexes=json.loads(Path('/private/tmp/cirrodata-release-gap-r1-20261116/indexes-replay/indexes.json').read_text())
source=next(r for r in indexes if r['baseline']==row['baseline'])
out=Path('/private/tmp/cirrodata-release-gap-r1-trace-20261116');out.mkdir(exist_ok=False)
workspace=out/'workspace';cid=row['case_id'];target=workspace/'inputs'/cid/'input.yaml';target.parent.mkdir(parents=True)
target.write_bytes((ROOT/row['input']).read_bytes());assert hashlib.sha256(target.read_bytes()).hexdigest()==row['input_sha256']
create_contract(workspace_value=str(workspace),run_id=cid,repo_value=source['repo'],base_ref=row['baseline'],
 query=yaml.safe_load(target.read_text())['description'],evidence_values=[str(target)],control_root_value=str(control))
reads=[];original=engine.git_output
def traced(repo,*args,**kwargs):
 value=original(repo,*args,**kwargs)
 if args[:2]==('cat-file','blob'):
  frame=inspect.currentframe().f_back;state=frame.f_locals
  reads.append({'path':state.get('path'),'bytes':len(value),'position':state.get('position'),
   'charged_before':state.get('inspected_bytes'),'origin':state.get('proposals',{}).get(state.get('path'),{}).get('companion_origin'),
   'business_candidate':state.get('path') in state.get('business_candidates',{}),
   'depth':state.get('companion_depth',{}).get(state.get('path'),0)})
 return value
engine.git_output=traced;started=time.monotonic()
report=engine.investigate_run(workspace,cid,relation_index=Path(source['index']),control_root=control)
original_report=json.loads((ROOT/row['frozen_report']).read_text())
rejected=json.loads((HERE.parent/'candidate-1/checks/final/indexes-replay/replay/reports'/(cid+'.report.json')).read_text())
core=lambda d:[(r['path'],r['blob_id'],r['inspection_status']) for r in d['files']]
assert core(report)==core(rejected) and report['budget']['inspected_bytes']==rejected['budget']['inspected_bytes']
(HERE/'trace.json').write_text(json.dumps({'behavior_commit':candidate['commit'],'case_id':cid,'reads':reads,
 'recorded_blob_bytes':sum(r['bytes'] for r in reads),'inspected_bytes':report['budget']['inspected_bytes'],
 'elapsed_seconds':time.monotonic()-started,'matches_rejected_prediction':True,'private_labels_read':False,
 'purpose':'development diagnosis; one extra execution, not another independent case'},ensure_ascii=False,indent=2)+'\n')
print(json.dumps([{'path':r['path'].rsplit('/',1)[-1] if r['path'] else None,'bytes':r['bytes'],
 'before':r['charged_before'],'depth':r['depth'],'origin':(r['origin'] or {}).get('symbol')} for r in reads],indent=2))
