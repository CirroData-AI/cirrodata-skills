"""Rebind sealed source-only orchestration to an explicit clean control and repos."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

COMPARISON='6e08091309c420dc9c1dcead4729bb6a8f1fc50b'
COMPARISON_ARCHIVE='clean-6e08091-v1'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(control,expected):
    assert subprocess.check_output(['git','-C',str(control),'rev-parse','HEAD']).decode().strip()==expected
    assert not subprocess.check_output(['git','-C',str(control),'status','--porcelain','--untracked-files=all'])


def run(root,expected,phase,repositories):
    control=root/'control';clean(control,expected)
    original=control/'evaluation/evidence/0.18.0/clean-e1687df-v1'
    manifest=json.loads((original/'inventory.json').read_bytes())
    bound={r['path']:r for r in manifest['files']}
    old_repos={'7f5ba43de6c7f148e1dacdb7cb838394d2ec1537':'/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31',
        '5dbec55b399c2c4323f565bb2c6745cacb574416':'/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41',
        'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36':'/private/tmp/v018-clean-758b02e.t399O5/doris40'}
    replacements=[('/private/tmp/v018-clean-quality.SvHoIv/control',str(control)),
        ('clean-cea00d7-v1',COMPARISON_ARCHIVE),
        ('cea00d731769497beb62074000bffdd2da279ecb',COMPARISON)]
    for commit,old in old_repos.items():
        repo=repositories[commit]
        assert subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()==commit
        assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--untracked-files=all'])
        replacements.append((old,str(repo)))
    paths={'investigation':['investigation/replay.py'],'recovery':['recovery/recover.py','recovery/drift.py'],
           'non-regression':['non-regression/replay.py']}[phase]
    env={k:v for k,v in os.environ.items() if k not in ('RUN_ID','RUN_MANIFEST','RUN_DIR','CIRRODATA_WORKSPACE')}
    env.update(PYTHONPATH=str(control),PYTHONDONTWRITEBYTECODE='1',CIRRODATA_SKILLS_ROOT=str(control))
    entries=[]
    for relative in paths:
        source=original/relative
        assert sha(source)==bound[relative]['sha256'] and source.stat().st_size==bound[relative]['size_bytes']
        text=source.read_text();applied=[]
        for old,new in replacements:
            count=text.count(old)
            if count:text=text.replace(old,new);applied.append({'old':old,'new':new,'count':count})
        target=root/relative;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('x') as handle:handle.write(text)
        log=target.with_suffix('.log')
        with log.open('xb') as handle:
            result=subprocess.run([sys.executable,'-B',str(target),expected],cwd=control,env=env,
                stdout=handle,stderr=subprocess.STDOUT)
        clean(control,expected)
        entries.append({'source':str(source.relative_to(control)),'source_sha256':sha(source),
            'generated':relative,'generated_sha256':sha(target),'literal_adapter':applied,
            'log':str(log.relative_to(root)),'log_sha256':sha(log),'returncode':result.returncode})
        receipt=root/(phase+'-orchestration.json')
        with receipt.open('x' if len(entries)==1 else 'w') as handle:
            handle.write(json.dumps({'control_commit':expected,'control_worktree_clean':True,
                'orchestrator_sha256':sha(Path(__file__)),'entries':entries,
                'runtime_executed':False,'held_out_claim':False,'automatic_mutation_authorized':False},indent=2)+'\n')
        if result.returncode:raise RuntimeError(f'{relative} failed; preserved {log}')
        print(relative,'PASS',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--expected',required=True)
    parser.add_argument('--phase',choices=('investigation','recovery','non-regression'),required=True)
    parser.add_argument('--repo',action='append',required=True)
    args=parser.parse_args();repositories={}
    for value in args.repo:
        commit,path=value.split('=',1)
        if commit in repositories:raise ValueError('duplicate repository baseline')
        repositories[commit]=Path(path).resolve()
    run(args.root.resolve(),args.expected,args.phase,repositories)
