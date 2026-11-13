"""Trial-only raw Git read cost journal. No ranking, routing or semantic analysis."""
import argparse, hashlib, json, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--workspace',required=True,type=Path); p.add_argument('--repo',required=True,type=Path)
p.add_argument('action',choices=['paths','read']); p.add_argument('value'); p.add_argument('lines',nargs='*',type=int)
a=p.parse_args(); ledger=a.workspace/'raw-git-reads.jsonl'
rows=[json.loads(v) for v in ledger.read_text().splitlines()] if ledger.exists() else []
def git(*args): return subprocess.check_output(['git','-C',str(a.repo),*args])
if a.action=='paths':
    matches=[v for v in git('ls-tree','-r','--name-only','HEAD').decode().splitlines() if a.value.lower() in v.lower()]
    print(json.dumps({'paths':matches[:100],'truncated':len(matches)>100,'kind':'filename_metadata_not_source_read'})); raise SystemExit
path=a.value
if path.startswith('/') or '..' in Path(path).parts: raise SystemExit('invalid repository path')
blob=git('rev-parse','HEAD:'+path).decode().strip(); size=int(git('cat-file','-s',blob))
prior=next((r for r in rows if r.get('blob')==blob and r.get('status')=='read'),None)
cache=a.workspace/'raw-git-cache'/blob
physical=0 if prior else size
if size>65536 or sum(r.get('physical_bytes',0) for r in rows)+physical>1048576 or (not prior and len({r['blob'] for r in rows if r.get('status')=='read'})>=64):
    record={'path':path,'blob':blob,'size':size,'physical_bytes':0,'status':'budget_denied'}
    with ledger.open('a') as h: h.write(json.dumps(record)+'\n')
    print(json.dumps(record)); raise SystemExit(2)
if prior: data=cache.read_bytes()
else:
    data=git('show','HEAD:'+path); cache.parent.mkdir(exist_ok=True); cache.write_bytes(data)
lines=data.decode(errors='replace').splitlines(); start,end=(a.lines+[1,len(lines)])[:2] if a.lines else (1,len(lines))
assert 1<=start<=end
record={'path':path,'blob':blob,'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),'physical_bytes':physical,'status':'read','cached':bool(prior),'line_start':start,'line_end':min(end,len(lines))}
with ledger.open('a') as h: h.write(json.dumps(record)+'\n')
print(json.dumps(record))
for i in range(start-1,min(end,len(lines))): print(f'{i+1}: {lines[i]}')
