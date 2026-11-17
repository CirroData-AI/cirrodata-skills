"""Freeze one isolated F1 behavior snapshot before a fixed20 comparison."""
import datetime,hashlib,json,os,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
protocol=json.loads((HERE/'protocol.json').read_text());base=protocol['base_commit']
control=Path('/private/tmp/cirrodata-f1-cross-file-20261117/control');assert not control.exists()
names=['cirrodata_skills/conversion_entry_navigation.py','cirrodata_skills/localization_investigation.py','cirrodata_skills/native_companions.py','cirrodata_skills/relation_index.py','cirrodata_skills/investigation_cycle.py','tests/test_conversion_entry_navigation.py']
def run(cmd,cwd):
 with (HERE/'freeze.log').open('ab') as log:
  result=subprocess.run(cmd,cwd=cwd,stdout=log,stderr=subprocess.STDOUT)
 assert result.returncode==0,(cmd,result.returncode)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==base
control.parent.mkdir(exist_ok=False)
run(['git','clone','--shared','--quiet',str(ROOT),str(control)],ROOT)
for name in names:shutil.copy2(ROOT/name,control/name)
run(['git','add','--',*names],control)
run(['git','-c','user.name=Codex Local Snapshot','-c','user.email=codex-local@example.invalid','commit','-m','F1 exact conversion entry and indexed native continuation candidate'],control)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=control,text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
data={'format':'f1-frozen-candidate/v1','base_commit':base,'commit':commit,'control':str(control),'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'behavior_snapshot':1,'protocol_sha256':hashlib.sha256((HERE/'protocol.json').read_bytes()).hexdigest(),'design_sha256':hashlib.sha256((HERE/'design-before-implementation.json').read_bytes()).hexdigest(),'sha256':{name:hashlib.sha256((control/name).read_bytes()).hexdigest() for name in names}}
p=HERE/'candidate.json';assert not p.exists();p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(json.dumps(data,ensure_ascii=False))
with (HERE/'implementation.patch').open('wb') as f:subprocess.run(['git','diff',base,commit,'--',*names],cwd=control,stdout=f,check=True)
run(['git','bundle','create',str(HERE/'frozen-candidate.bundle'),'HEAD','^'+base],control)
