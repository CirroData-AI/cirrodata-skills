"""Read-only R0 index forensics, not a production retrieval rule or approval."""
import hashlib,json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
old_config=ROOT/'evaluation/finalization/v0180-sources-persistent.json'
new_config=Path('/private/tmp/cirrodata-bounded-20261115/indexes.json')
new={r['baseline']:r for r in json.loads(new_config.read_text())}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for item in json.loads(old_config.read_text())['sources']:
 if item['branch'] not in ('branch-3.1','branch-4.0','branch-4.1'):continue
 baseline=item['baseline'];left=Path(item['index']).expanduser()/'files.jsonl'
 right=Path(new[baseline]['index'])/'files.jsonl'
 assert sha(left)==item['index_files_sha256']['files.jsonl']
 old={r['path']:r for r in map(json.loads,left.read_text().splitlines())}
 current={r['path']:r for r in map(json.loads,right.read_text().splitlines())}
 assert set(old)==set(current)
 changed=[{'path':p,'old_is_test':old[p].get('is_test'),'new_is_test':current[p].get('is_test')}
          for p in sorted(old) if old[p].get('is_test')!=current[p].get('is_test')]
 source_extensions={'.java','.cpp','.cc','.c','.h','.hpp'}
 delta=[r for r in changed if Path(r['path']).suffix in source_extensions]
 rows.append({'branch':item['branch'],'baseline':baseline,'old_index_sha256':sha(left),
   'new_index_sha256':sha(right),'same_paths':True,'role_changes':changed,
   'source_extension_role_changes':delta,'global_source_count_delta':sum(
     int(not r['new_is_test'])-int(not r['old_is_test']) for r in delta),
   'interpretation':'Index role changes are possible counter causes, not proof of query candidate membership.'})
out={'format':'release-gap-role-forensics/v1','operator_sha256':sha(Path(__file__)),
 'source_config_sha256':sha(old_config),'new_config_sha256':sha(new_config),'rows':rows,
 'independent_review':False,'new_prediction':False,'source_body_reads':0,'automatic_mutation_authorized':False}
with (HERE/'role-forensics.json').open('x') as f:f.write(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps([{'branch':r['branch'],'all_changes':len(r['role_changes']),
 'source_changes':len(r['source_extension_role_changes']),'global_source_count_delta':r['global_source_count_delta']} for r in rows]))
