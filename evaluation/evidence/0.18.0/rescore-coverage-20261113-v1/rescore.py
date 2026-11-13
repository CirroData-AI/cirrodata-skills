"""Re-consume frozen 4b13e25 predictions with the newly approved coverage receipt; no prediction rerun."""
import hashlib, json, shutil, sys
from pathlib import Path
from evaluation.investigation_quality import evaluate
from evaluation.review_consumption import consume_reviews
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
root = Path('.').resolve()
final, out = root / sys.argv[1], (root / sys.argv[2])
repos = {k: Path(v) for k, v in (a.split('=', 1) for a in sys.argv[3:])}
packet = root / 'evaluation/global-investigation-labels-v4'
shutil.copytree(final, out, ignore=shutil.ignore_patterns('quality', '*.log', 'final-decision.json'))
shutil.os.remove(out / 'inventory.json')
q = out / 'quality'; q.mkdir()
for n in ('baseline.json', 'candidate.json', 'thresholds-v1.json', 'input-lock.json', 'scoring-protocol-v2.json'):
    shutil.copyfile(final / 'quality' / n, q / n)
shutil.copytree(final / 'quality/retained-baseline', q / 'retained-baseline')
ref = lambda p: {'path': str(p.relative_to(out)), 'sha256': sha(p)}
pref = lambda p: {'path': str(p.relative_to(packet)), 'sha256': sha(p)}
human = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
approved = packet / 'review-submissions/2026-11-13-coverage-only-delta-approved-v1'
frozen = packet / 'review-submissions/2026-11-08-coverage-only-delta-v1'
kw = {'repositories': repos, 'review_batch_ref': pref(frozen / 'batch.json'),
      'review_receipt_ref': pref(approved / 'receipt.json'),
      'extension_inventory_ref': pref(packet / 'extension-inventory-v1.json')}
(q / 'consumption.json').write_text(json.dumps(consume_reviews(packet, human, sha(human), **kw), ensure_ascii=False, indent=2) + '\n')
r = evaluate(out, packet, human, sha(human), ref(q / 'baseline.json'), ref(q / 'candidate.json'),
    ref(q / 'thresholds-v1.json'), ref(q / 'input-lock.json'), scoring_protocol_ref=ref(q / 'scoring-protocol-v2.json'), **kw)
(q / 'quality.json').write_text(json.dumps(r, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: r[k] for k in ('status', 'scored_autonomous_cases', 'scored_assisted_cases', 'domain_counts', 'checks', 'original_metrics', 'extension_metrics')}, ensure_ascii=False, indent=1))
for c in r['cases']:
    if c.get('candidate'): print(c['case_id'], c['assistance'], 'cand', c['candidate']['complete_responsibility_hit'], 'base', c['baseline']['complete_responsibility_hit'])
    else: print(c['case_id'], c['gaps'])
