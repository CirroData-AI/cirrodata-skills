"""Freeze P2 behavior and an independent clean baseline before fixed comparisons."""
import datetime,hashlib,json,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
p=json.loads((HERE/'protocol.json').read_text());base=p['base_commit']
parent=Path('/private/tmp/cirrodata-p2-catalog-20261117');assert not parent.exists();parent.mkdir()
names=['cirrodata_skills/helper_continuations.py','cirrodata_skills/investigation_feedback.py','cirrodata_skills/investigation_cycle.py','tests/test_compact_helper_catalog.py']
def run(command,cwd):
 with (HERE/'freeze.log').open('ab') as log:r=subprocess.run(command,cwd=cwd,stdout=log,stderr=subprocess.STDOUT)
 assert r.returncode==0,(command,r.returncode)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==base
for name in ('baseline-control','control'):run(['git','clone','--shared','--quiet',str(ROOT),str(parent/name)],ROOT)
control=parent/'control'
for name in names:shutil.copy2(ROOT/name,control/name)
run(['git','add','--',*names],control)
run(['git','-c','user.name=Codex Local Snapshot','-c','user.email=codex-local@example.invalid','commit','-m','P2 compact helper filenames and reuse verified lookup tables'],control)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=control,text=True).strip();assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
c={'format':'p2-frozen-candidate/v1','base_commit':base,'commit':commit,'control':str(control),'baseline_control':str(parent/'baseline-control'),'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'behavior_snapshot':1,'protocol_sha256':hashlib.sha256((HERE/'protocol.json').read_bytes()).hexdigest(),'operator_sha256':hashlib.sha256((ROOT/'evaluation/h1-unbound-helper-20261117/followup_operator.py').read_bytes()).hexdigest(),'sha256':{name:hashlib.sha256((control/name).read_bytes()).hexdigest() for name in names}}
with (HERE/'candidate.json').open('x') as f:json.dump(c,f,ensure_ascii=False,indent=2);f.write('\n')
with (HERE/'implementation.patch').open('xb') as f:subprocess.run(['git','diff',base,commit,'--',*names],cwd=control,stdout=f,check=True)
run(['git','bundle','create',str(HERE/'frozen-candidate.bundle'),'HEAD','^'+base],control)
print(json.dumps(c,ensure_ascii=False))
