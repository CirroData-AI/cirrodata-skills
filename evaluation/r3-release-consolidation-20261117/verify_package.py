"""One exact clean internal package run plus installed-only synthetic CLI probe."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


def main():
    p=argparse.ArgumentParser();p.add_argument('--control',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--candidate-commit',required=True);args=p.parse_args()
    control=args.control.resolve();out=args.output.resolve();out.mkdir()
    def git(*argv):return subprocess.check_output(['git','-C',str(control),*argv],text=True).strip()
    assert git('rev-parse','HEAD')==args.candidate_commit and not git('status','--porcelain')
    env={k:v for k,v in os.environ.items() if k not in ('RUN_ID','RUN_DIR','RUN_MANIFEST','CIRRODATA_WORKSPACE','PYTHONPATH','CIRRODATA_SKILLS_ROOT')}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(control),CIRRODATA_SKILLS_ROOT=str(control),
        PIP_NO_INDEX='1',PIP_NO_BUILD_ISOLATION='0',PIP_DISABLE_PIP_VERSION_CHECK='1')
    def save(name,value):(out/name).write_text(json.dumps(value,indent=2)+'\n')
    cmd=['make','release-package','PYTHON='+sys.executable,'RELEASE_BUILD_PYTHON=python3',
         'RELEASE_DIST_DIR='+str(out/'dist'),'RELEASE_SMOKE_DIR='+str(out/'installed')]
    start=time.monotonic()
    with (out/'release-package.log').open('x') as f:
        r=subprocess.run(cmd,cwd=control,env=env,stdout=f,stderr=subprocess.STDOUT)
    record={'command':cmd,'cwd':str(control),'candidate_commit':args.candidate_commit,
        'returncode':r.returncode,'elapsed_seconds':time.monotonic()-start,
        'control_clean_before':True,'control_clean_after':not bool(git('status','--porcelain')),
        'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'channel':'internal_unreleased'}
    save('package-execution.json',record)
    assert r.returncode==0 and record['control_clean_after'],'preserve failed package run'
    wheel=next((out/'dist').glob('*.whl'))
    manifest=json.loads((out/'dist/release-manifest.json').read_text())
    assert manifest['source_commit']==args.candidate_commit and manifest['source_dirty'] is False
    log=(out/'release-package.log').read_text();match=re.search(r'Ran (\d+) tests in ([\d.]+)s\s+OK',log)
    assert match
    save('test-result.json',{'count':int(match[1]),'seconds':float(match[2]),'candidate_commit':args.candidate_commit,'status':'passed'})
    cmd=[sys.executable,'-B',str(control/'evaluation/r3-release-consolidation-20261117/installed_probe.py'),
        '--target',str(out/'installed/target'),'--output',str(out/'investigation'),
        '--candidate-commit',args.candidate_commit,'--wheel',str(wheel)]
    start=time.monotonic()
    with (out/'installed-investigation.log').open('x') as f:
        r=subprocess.run(cmd,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
    save('probe-execution.json',{'command':cmd,'returncode':r.returncode,'elapsed_seconds':time.monotonic()-start,
        'candidate_commit':args.candidate_commit})
    assert r.returncode==0,'preserve installed probe failure'
    assert not git('status','--porcelain')
    save('completed.json',{'status':'passed','candidate_commit':args.candidate_commit,
        'test_count':int(match[1]),'channel':'internal_unreleased','Doris_predictions':0,'behavior_candidates':0})
    print(json.dumps(json.loads((out/'completed.json').read_text())))


if __name__=='__main__':main()
