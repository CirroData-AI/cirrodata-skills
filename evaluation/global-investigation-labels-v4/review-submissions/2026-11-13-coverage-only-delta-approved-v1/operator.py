"""Register gaotianpeng's verbatim whole-batch reply to the frozen coverage-only delta batch."""
import hashlib, json, shutil, sys
from pathlib import Path
from evaluation.investigation_arms import BoundReader
from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.review_batches import FLAGS, consume_batch

REPLY = ("覆盖批次 547853d5；支持本批\n例外：无\n"
         "参与情况：未参与定位或规则修改；结论前未看过预测排名\n")
ATTRIBUTION = ("2026-11-13 kingstar158 在对话中转贴，并确认：gaotianpeng的结论，对各项进行了核对。\n")
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, v):
    with p.open('x') as h: h.write(json.dumps(v, ensure_ascii=False, indent=2) + '\n')

packet, output = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
repos = {k: Path(v) for k, v in (a.split('=', 1) for a in sys.argv[3:])}
frozen = packet / 'review-submissions/2026-11-08-coverage-only-delta-v1'
verify_inventory(frozen)
batch = json.loads((frozen / 'batch.json').read_bytes())
if not batch['batch_sha256'].startswith('547853d5') or len(batch['changes']) != 30:
    raise ValueError('reply must bind the exact frozen 30-item batch')
output.mkdir(parents=True, exist_ok=False)
(output / 'response.original.md').write_text('# gaotianpeng 覆盖批次回复（原文）\n\n' + REPLY + '\n## 来源\n\n' + ATTRIBUTION)
ref = lambda p: {'path': str(p.relative_to(packet)), 'sha256': sha(p)}
receipt = {'format': 'review-delta-receipt/v1', 'batch_sha256': batch['batch_sha256'],
    'reviewer': 'gaotianpeng', 'source': 'explicit_human_response',
    'independence': dict.fromkeys(FLAGS, False),
    'decisions': {c['item_id']: 'approve' for c in batch['changes']},
    'response': ref(output / 'response.original.md')}
write(output / 'receipt.json', receipt)
state = consume_batch(BoundReader(packet), ref(frozen / 'batch.json'), repos, ref(output / 'receipt.json'))
write(output / 'consumption.json', state)
write(output / 'approved-anchor.json', {'format': 'review-delta-anchor/v1',
    'batch': ref(frozen / 'batch.json'), 'receipt': ref(output / 'receipt.json')})
shutil.copyfile(Path(__file__), output / 'operator.py')
write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
    'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
print(json.dumps({'members': verify_inventory(output), 'approved': len(state['approved_items']),
    'unknown': len(state['unknown_items']), 'rejected': len(state['rejected_items']),
    'coverage_labels': len(state['coverage']), 'source_labels': len(state['labels'])}))
