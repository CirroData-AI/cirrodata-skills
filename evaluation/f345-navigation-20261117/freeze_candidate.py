"""Freeze F3/F4/F5 behavior and an independent clean baseline before fixed comparisons."""
import datetime,hashlib,json,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
p=json.loads((HERE/'protocol.json').read_text());base=p['base_commit']
parent=Path('/private/tmp/cirrodata-f345-20261117');assert not parent.exists();parent.mkdir()
names=['cirrodata_skills/fragment_requests.py', 'cirrodata_skills/groovy_body_navigation.py', 'cirrodata_skills/helper_continuations.py', 'cirrodata_skills/helper_fragment_review.py', 'cirrodata_skills/investigation_cycle.py', 'cirrodata_skills/investigation_feedback.py', 'cirrodata_skills/investigation_session.py', 'cirrodata_skills/investigation_summary.py', 'schemas/fragment-investigation.schema.json', 'tests/test_declaration_navigation.py']
def run(command,cwd):
 with (HERE/'freeze.log').open('ab') as log:r=subprocess.run(command,cwd=cwd,stdout=log,stderr=subprocess.STDOUT)
 assert r.returncode==0,(command,r.returncode)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==base
for name in ('baseline-control','control'):run(['git','clone','--shared','--quiet',str(ROOT),str(parent/name)],ROOT)
control=parent/'control'
for name in names:shutil.copy2(ROOT/name,control/name)
run(['git','add','--',*names],control)
run(['git','-c','user.name=Codex Local Snapshot','-c','user.email=codex-local@example.invalid','commit','-m','F345 bounded declaration navigation and conditional SQL argument evidence'],control)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=control,text=True).strip();assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
c={'format':'f345-frozen-candidate/v1','base_commit':base,'commit':commit,'control':str(control),'baseline_control':str(parent/'baseline-control'),'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'behavior_snapshot':1,'protocol_sha256':hashlib.sha256((HERE/'protocol.json').read_bytes()).hexdigest(),'operator_sha256':{name:hashlib.sha256((HERE/(name+'_operator.py')).read_bytes()).hexdigest() for name in ('comparison','execution')},'design_refinement_sha256':hashlib.sha256((HERE/'design-refinement-1.json').read_bytes()).hexdigest(),'sha256':{name:hashlib.sha256((control/name).read_bytes()).hexdigest() for name in names}}
with (HERE/'candidate.json').open('x') as f:json.dump(c,f,ensure_ascii=False,indent=2);f.write('\n')
with (HERE/'implementation.patch').open('xb') as f:subprocess.run(['git','diff',base,commit,'--',*names],cwd=control,stdout=f,check=True)
run(['git','bundle','create',str(HERE/'frozen-candidate.bundle'),'HEAD','^'+base],control)
print(json.dumps(c,ensure_ascii=False))
