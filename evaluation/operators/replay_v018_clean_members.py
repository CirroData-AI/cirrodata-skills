"""Reuse sealed replay orchestrators on a new clean control, not new authority."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(control, *args):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(control),*args]).decode().strip()


def clean(control, expected):
    assert git(control,'rev-parse','HEAD')==expected
    assert not git(control,'status','--porcelain','--untracked-files=all')


def run(root, expected, phase):
    control=root/'control';clean(control,expected)
    original=control/'evaluation/evidence/0.18.0/clean-e1687df-v1'
    inventory=json.loads((original/'inventory.json').read_bytes())
    bound={r['path']:r for r in inventory['files']}
    paths={'investigation':['investigation/replay.py'],
           'recovery':['recovery/recover.py','recovery/drift.py'],
           'non-regression':['non-regression/replay.py'],'quality':['quality/consume.py']}
    env={k:v for k,v in os.environ.items() if k not in
         ('RUN_ID','RUN_MANIFEST','RUN_DIR','CIRRODATA_WORKSPACE')}
    env.update(PYTHONPATH=str(control),PYTHONDONTWRITEBYTECODE='1',CIRRODATA_SKILLS_ROOT=str(control))
    transformations=[('/private/tmp/v018-clean-quality.SvHoIv/control',str(control)),
                     ('clean-cea00d7-v1','clean-e1687df-v1'),
                     ('cea00d731769497beb62074000bffdd2da279ecb',
                      'e1687df6831ae62c56c1058acbdd302693182251')]
    entries=[]
    for relative in paths[phase]:
        source=original/relative
        assert sha(source)==bound[relative]['sha256'] and source.stat().st_size==bound[relative]['size_bytes']
        text=source.read_text()
        applied=[]
        for old,new in transformations:
            count=text.count(old)
            if count:
                text=text.replace(old,new);applied.append({'old':old,'new':new,'count':count})
        target=root/relative;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('x') as handle:handle.write(text)
        log=target.with_suffix('.log')
        with log.open('xb') as handle:
            process=subprocess.run([sys.executable,'-B',str(target),expected],cwd=control,
                env=env,stdout=handle,stderr=subprocess.STDOUT)
        entries.append({'source':str(source.relative_to(control)),'source_sha256':sha(source),
            'generated':relative,'generated_sha256':sha(target),'literal_adapter':applied,
            'log':str(log.relative_to(root)),'log_sha256':sha(log),'returncode':process.returncode})
        clean(control,expected)
        # Persist failed orchestration too. Retry with a new output root;
        # never replace a completed report or silently edit the sealed source.
        receipt=root/(phase+'-orchestration.json')
        receipt.write_text(json.dumps({'control_commit':expected,'control_worktree_clean':True,
            'entries':entries,'runtime_executed':False,'held_out_claim':False,
            'automatic_mutation_authorized':False},indent=2)+'\n')
        if process.returncode:
            raise RuntimeError(f'{relative} failed; preserved {log}')
        print(relative,'PASS',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--expected',required=True)
    parser.add_argument('--phase',choices=['investigation','recovery','non-regression','quality'],required=True)
    args=parser.parse_args();run(args.root.resolve(),args.expected,args.phase)
