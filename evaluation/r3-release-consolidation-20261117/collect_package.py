"""Preserve the exact package, installed origins, raw CLI logs and cost evidence."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
record=json.loads((HERE/'candidate.json').read_text());source=Path(record['package_output'])
execution=json.loads((source/'package-execution.json').read_text());target=source/'installed/target'
retry=json.loads((HERE/'probe-retry-execution.json').read_text())
assert execution['returncode']==retry['returncode']==0
assert execution['candidate_commit']==retry['candidate_commit']==record['candidate_commit']
test_result=json.loads((source/'test-result.json').read_text())
completed={'status':'passed','candidate_commit':record['candidate_commit'],'test_count':test_result['count'],
    'channel':'internal_unreleased','product_unchanged':True,'harness_correction_preserved':True}
probe=json.loads((source/'investigation-final/result.json').read_text());installed=Path(probe['installed_root'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=json.loads((HERE/'inputs.json').read_text())
proof=[]
for name,digest in inputs['behavior_files'].items():
    file=target/name if name.startswith('cirrodata_skills/') else installed/name
    assert file.is_file() and sha(file)==digest,name
    proof.append({'path':name,'sha256':digest})
# Emulate the index helper's import prefix, proving it could not fall back to
# an editable source checkout even though runtime dependencies live in the venv.
env=os.environ.copy();env.pop('CIRRODATA_SKILLS_ROOT',None)
env.update(PYTHONPATH=str(target),PYTHONDONTWRITEBYTECODE='1')
code='''import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import cirrodata_skills
import scripts.build_repo_index as index
print(json.dumps({'package':str(Path(cirrodata_skills.__file__).resolve()),'index_script':str(Path(index.__file__).resolve())}))
'''
r=subprocess.run([sys.executable,'-B','-c',code,str(installed)],cwd=source/'investigation-final',env=env,text=True,capture_output=True)
(source/'module-origins.stdout').write_text(r.stdout);(source/'module-origins.stderr').write_text(r.stderr)
assert r.returncode==0
origins=json.loads(r.stdout)
assert Path(origins['package']).is_relative_to(target)
assert Path(origins['index_script']).is_relative_to(installed)
(source/'installed-byte-equivalence.json').write_text(json.dumps({'candidate_commit':record['candidate_commit'],
    'matched_files':len(proof),'installed_only':True,'origins':origins,'files':proof},indent=2)+'\n')
assert sha(next((source/'dist').glob('*.whl')))==probe['wheel_sha256']
out=HERE/'package';out.mkdir()
for name in ('dist','investigation','investigation-final'):
    shutil.copytree(source/name,out/name,ignore=shutil.ignore_patterns('.git','__pycache__'))
for name in ('investigation','investigation-final'):
    subprocess.run(['git','-C',str(source/name/'synthetic-repo'),'bundle','create',
        str(out/name/'synthetic-fixture.bundle'),'--all'],check=True)
for name in ('release-package.log','package-execution.json','test-result.json','probe-execution.json',
             'installed-investigation.log','module-origins.stdout','module-origins.stderr','installed-byte-equivalence.json'):
    shutil.copy2(source/name,out/name)
(out/'completed.json').write_text(json.dumps(completed,indent=2)+'\n')
def ref(path):return {'path':str(path.relative_to(ROOT)),'sha256':sha(path)}
receipt={'format':'r3-internal-package-evidence/v1','candidate_commit':record['candidate_commit'],
    'channel':'internal_unreleased','package_execution':ref(out/'package-execution.json'),
    'release_manifest':ref(out/'dist/release-manifest.json'),'installed_probe':ref(out/'investigation-final/result.json'),
    'test_count':completed['test_count'],'CI':'not_executed','release_authorized':False}
(HERE/'engineering-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'candidate_commit':record['candidate_commit'],'test_count':completed['test_count'],
    'installed_files_verified':len(proof),'wheel_sha256':probe['wheel_sha256'],'cost':probe['cost']},indent=2))
