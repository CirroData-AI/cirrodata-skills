"""Register gaotianpeng's evidence_insufficient rulings on six disputed/unreviewed cases."""
import hashlib, json, shutil, sys
from pathlib import Path
from evaluation.investigation_arms import BoundReader
from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.review_batches import FLAGS, make_batch, consume_batch, render_batch
CASES = ['issue-60213-cloud-restore-state', 'community-69062-v1', 'historical-storage-68715-v1',
         'issue-64828-integer-division-boundary', 'development-68716-41-v1', 'community-68722-v1']
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, v):
    with p.open('x') as h: h.write(json.dumps(v, ensure_ascii=False, indent=2) + '\n')
packet, output, reply = (Path(a).resolve() for a in sys.argv[1:4])
repos = {k: Path(v) for k, v in (a.split('=', 1) for a in sys.argv[4:])}
anchor = packet / 'review-submissions/2026-11-13-context-delta-approved-v1'
verify_inventory(anchor)
ref = lambda p: {'path': str(p.relative_to(packet)), 'sha256': sha(p)}
drafts = {r['case_id']: r for r in json.loads((packet /
    'review-requests/2026-11-08-clean-98c83ab-consolidated-v1/review-drafts.json').read_bytes())['cases']}
output.mkdir(parents=True, exist_ok=False)
shutil.copyfile(reply, output / 'response.original.md')
write(output / 'case-decisions.proposal.json', {'format': 'review-case-proposals/v1', 'cases': [
    {**{k: drafts[c][k] for k in ('case_id', 'baseline_commit', 'input_sha256')}, 'decision': 'evidence_insufficient'} for c in CASES]})
batch = make_batch(BoundReader(packet), [ref(anchor / 'approved-anchor.json')], [ref(output / 'case-decisions.proposal.json')], repos)
ch = [(c['after'] or c['before']) for c in batch['changes']]
summary = [(x['subject']['case_id'], x['field'], (c['before'] or {}).get('value'), (c['after'] or {}).get('value'))
           for x, c in zip(ch, batch['changes'])]
print(json.dumps(summary, ensure_ascii=False, indent=0))
bad = [s for s in summary if s[1] != 'case_decision' or s[3] != 'evidence_insufficient' or s[0] not in CASES]
if bad or len(summary) != 6: raise ValueError('unexpected batch content')
write(output / 'batch.json', batch)
write(output / 'receipt.json', {'format': 'review-delta-receipt/v1', 'batch_sha256': batch['batch_sha256'],
    'reviewer': 'gaotianpeng', 'source': 'explicit_human_response', 'independence': dict.fromkeys(FLAGS, False),
    'decisions': {c['item_id']: 'approve' for c in batch['changes']}, 'response': ref(output / 'response.original.md')})
state = consume_batch(BoundReader(packet), ref(output / 'batch.json'), repos, ref(output / 'receipt.json'))
write(output / 'consumption.json', state)
write(output / 'approved-anchor.json', {'format': 'review-delta-anchor/v1', 'batch': ref(output / 'batch.json'), 'receipt': ref(output / 'receipt.json')})
(output / 'review-diff.md').write_text(render_batch(batch))
shutil.copyfile(Path(__file__), output / 'operator.py')
write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
    for p in sorted(output.rglob('*')) if p.is_file()]})
print(json.dumps({'approved': len(state['approved_items']), 'unknown': len(state['unknown_items'])}))
