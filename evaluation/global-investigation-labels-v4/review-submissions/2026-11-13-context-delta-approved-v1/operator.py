"""Register gaotianpeng's per-case context classification for unclassified files in frozen 4b13e25 predictions."""
import copy, hashlib, json, shutil, subprocess, sys
from pathlib import Path
from evaluation.investigation_arms import BoundReader
from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.review_batches import FLAGS, make_batch, consume_batch, render_batch

REPLY = "#51188; 无关；#66419；无关；#51062；无关；#51168;只读上下文；#61631；相关上下文；#67345；只读上下文； gaotianpeng回复\n"
NOTE = ("2026-11-13 kingstar158 在对话中转贴 gaotianpeng 的回复。每例只给出一个分类，"
        "登记时把该分类应用于 4b13e25 冻结预测中该例全部未分类的上下文文件（见 classified-paths.json）；"
        "未给出逐文件源码依据。\n")
CASES = {'issue-51188-mysql-local-infile': 'unrelated', 'issue-66419-mysql-load-reserved-identifier': 'unrelated',
         'issue-51062-modulo-boundary': 'unrelated', 'issue-51168-create-view-analysis': 'read_only',
         'historical-auth-61631-v1': 'relevant', 'historical-auth-67345-v1': 'read_only'}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, v):
    with p.open('x') as h: h.write(json.dumps(v, ensure_ascii=False, indent=2) + '\n')

packet, output, quality = (Path(a).resolve() for a in sys.argv[1:4])
repos = {k: Path(v) for k, v in (a.split('=', 1) for a in sys.argv[4:])}
anchor_dir = packet / 'review-submissions/2026-11-13-coverage-only-delta-approved-v1'
verify_inventory(anchor_dir)
ref = lambda p: {'path': str(p.relative_to(packet)), 'sha256': sha(p)}
base_state = json.loads((anchor_dir / 'consumption.json').read_bytes())
unclassified = {c['case_id']: c['unclassified_context_paths'] for c in json.loads(quality.read_bytes())['cases']}
output.mkdir(parents=True, exist_ok=False)
(output / 'response.original.md').write_text('# gaotianpeng 上下文分类回复（原文）\n\n' + REPLY + '\n## 来源与登记口径\n\n' + NOTE)
proposals, classified = [], {}
(output / 'payloads').mkdir()
for cid, role in CASES.items():
    paths = unclassified[cid]
    if not paths: raise ValueError('no unclassified paths for ' + cid)
    label = copy.deepcopy(base_state['labels'][cid])
    for p in paths:
        blob = subprocess.check_output(['git', '-C', str(repos[label['baseline_commit']]), 'rev-parse',
                                        label['baseline_commit'] + ':' + p]).decode().strip()
        if p in label['source_blobs']: raise ValueError('path already labeled: ' + p)
        label['source_blobs'][p] = blob
        if role == 'unrelated': label['unrelated_paths'].append(p)
        elif role == 'relevant': label['relevant_context_paths'].append(p)
        else: label['responsibility_groups'][0]['read_only_context'].append(p)
    classified[cid] = {'role': role, 'paths': paths}
    path = output / 'payloads' / (cid + '.source.json'); write(path, label); proposals.append(ref(path))
write(output / 'classified-paths.json', classified)
batch = make_batch(BoundReader(packet), [ref(anchor_dir / 'approved-anchor.json')], proposals, repos)
expected = sum(len(v['paths']) for v in classified.values())
fields = {c['after']['field'] for c in batch['changes'] if c['after']}
if len(batch['changes']) != expected or fields != {'context'} or any(c['before'] for c in batch['changes']):
    raise ValueError('batch must contain only the new context classifications: %d vs %d %s' % (len(batch['changes']), expected, fields))
write(output / 'batch.json', batch)
receipt = {'format': 'review-delta-receipt/v1', 'batch_sha256': batch['batch_sha256'], 'reviewer': 'gaotianpeng',
    'source': 'explicit_human_response', 'independence': dict.fromkeys(FLAGS, False),
    'decisions': {c['item_id']: 'approve' for c in batch['changes']}, 'response': ref(output / 'response.original.md')}
write(output / 'receipt.json', receipt)
state = consume_batch(BoundReader(packet), ref(output / 'batch.json'), repos, ref(output / 'receipt.json'))
write(output / 'consumption.json', state)
write(output / 'approved-anchor.json', {'format': 'review-delta-anchor/v1', 'batch': ref(output / 'batch.json'), 'receipt': ref(output / 'receipt.json')})
(output / 'review-diff.md').write_text(render_batch(batch))
shutil.copyfile(Path(__file__), output / 'operator.py')
write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
    for p in sorted(output.rglob('*')) if p.is_file()]})
print(json.dumps({'changes': len(batch['changes']), 'approved': len(state['approved_items']), 'unknown': len(state['unknown_items']),
    'by_case': {k: len(v['paths']) for k, v in classified.items()}}))
