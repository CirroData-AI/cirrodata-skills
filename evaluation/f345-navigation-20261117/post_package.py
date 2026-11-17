"""Verify installed bytes and record exact internal readiness without repeating make gates."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=load(HERE/'candidate.json');control=Path(c['control']);out=control.parent/'package'
assert load(out/'completed.json')['candidate_commit']==c['commit']
probe=load(out/'investigation/result.json');installed=Path(probe['installed_root']);target=out/'installed/target'
files=[]
for name in subprocess.check_output(['git','ls-files','cirrodata_skills','scripts','schemas'],cwd=control,text=True).splitlines():
 source=control/name;destination=target/name if name.startswith('cirrodata_skills/') else installed/name
 if source.suffix not in ('.py','.json') or not destination.is_file():continue
 assert sha(source)==sha(destination),name
 files.append({'path':name,'sha256':sha(source)})
for name,digest in c['sha256'].items():
 if name.startswith('tests/'):continue
 assert any(f['path']==name and f['sha256']==digest for f in files),name
(out/'installed-byte-equivalence.json').write_text(json.dumps({'candidate_commit':c['commit'],
 'matched_files':len(files),'installed_only':True,'files':files},indent=2)+'\n')
assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(control),CIRRODATA_SKILLS_ROOT=str(control))
wheel=next((out/'dist').glob('*.whl'));dist=out/'dist'
cmd=[sys.executable,'-B',str(control/'scripts/release_readiness.py'),'--root',str(control),'--wheel',str(wheel),
 '--manifest',str(dist/'release-manifest.json'),'--archive',str(next(dist.glob('*-release.tar.gz'))),
 '--checksums',str(dist/'release-checksums.txt'),'--team-trial-plan',str(control/'release/team-trial-plan.yaml'),
 '--output',str(out/'internal-readiness.json')]
start=time.monotonic()
with (out/'internal-readiness.log').open('x') as f:r=subprocess.run(cmd,cwd=control,env=env,stdout=f,stderr=subprocess.STDOUT)
report=load(out/'internal-readiness.json')
assert report['status']=='blocked' and report['source_commit']==c['commit'] and not report['automatic_release_authorized']
(out/'internal-readiness-execution.json').write_text(json.dumps({'command':cmd,'returncode':r.returncode,
 'elapsed_seconds':time.monotonic()-start,'expected_status':'blocked','product_version':'0.17.0',
 'note':'Existing stable-version plan is intentionally unmodified. This is exact internal package wiring only, not a configured0.18 quality or rc1 proof.'},indent=2)+'\n')
print(json.dumps({'installed_matching_files':len(files),'readiness':report['status'],'errors':report['errors']}))
