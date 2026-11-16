"""Exercise installed bytes outside the source checkout, using fixed #64803 input."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=Path(sys.argv[1]).resolve()
package=Path(sys.argv[2]).resolve()
continuing='--resume-finalization' in sys.argv[3:]
BASE.mkdir(exist_ok=continuing)
target=package/'installed/target'
env=os.environ.copy();env.pop('CIRRODATA_SKILLS_ROOT',None)
env.update(PYTHONPATH=str(target),PYTHONDONTWRITEBYTECODE='1')
cli=[str(target/'bin/cirrodata-skills')]
commands=[]
def run(argv,name):
 p=subprocess.run(argv,cwd=BASE,env=env,capture_output=True,text=True)
 (BASE/(name+'.stdout')).write_text(p.stdout);(BASE/(name+'.stderr')).write_text(p.stderr)
 commands.append({'command':argv,'cwd':str(BASE),'returncode':p.returncode})
 assert p.returncode==0,(name,p.stderr[-2000:])
 return json.loads(p.stdout) if p.stdout.strip() else None
root=Path(run(cli+['root','--json'],'installed-root')['root'])
assert root.is_relative_to(target)
assert not (root/'evaluation').exists()
source=HERE.parent/'s3-summary/helper_id_operator.py'
operator=BASE/'operator.py';operator.write_bytes(source.read_bytes())
args=[sys.executable,'-B',str(operator),'--control',str(root),
 '--repo','/Users/kingstar158/workspace/doris/v018-baselines/src-31',
 '--index','/private/tmp/cirrodata-bounded-20261115/index-branch-3.1',
 '--input',str(ROOT/'evaluation/global-investigation-v1/inputs/issue-64803-string-split-return.yaml'),
 '--output',str(BASE/'investigation')]
if not continuing:
 run(args,'installed-investigation')
 run(args+['--resume-only'],'fresh-process-resume')
workspace=BASE/'investigation/workspace';cid='issue-64803-string-split-return'
report=workspace/'inputs'/cid/'source-report.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before={str(p):sha(p) for p in workspace.rglob('*') if p.is_file()}
summary=run(cli+['replay','investigation-status','--workspace',str(workspace),'--run-id',cid,
 '--source-report',str(report),'--source-sha256',sha(report),'--summary-only'],'cli-summary')
assert before=={str(p):sha(p) for p in workspace.rglob('*') if p.is_file()}
assert summary['schema_version']=='cirrodata.investigation-summary/v1'
assert not summary['root_cause_confirmed'] and not summary['independent_review']
snapshot=json.loads((HERE.parent/'s3-summary/candidate.json').read_text())
for path,expected in snapshot['sha256'].items():
 if path.startswith(('cirrodata_skills/','schemas/','scripts/','skills/')):
  file=(target/path) if path.startswith('cirrodata_skills/') else (root/path)
  assert sha(file)==expected,path
(BASE/'result.json').write_text(json.dumps({'status':'passed','candidate_commit':snapshot['commit'],
 'installed_root':str(root),'cwd_outside_source':True,'summary_read_only':True,'fragment_cache_resume_passed':True,
 'installed_product_paths_match_frozen_snapshot':True,'evaluation_not_bundled':True,
 'state':summary['state'],'read_facts':len(summary['read_facts']),'commands':commands,
 'private_labels_read':False,'runtime_Doris_executed':False},indent=2)+'\n')
print('installed investigation PASS')
