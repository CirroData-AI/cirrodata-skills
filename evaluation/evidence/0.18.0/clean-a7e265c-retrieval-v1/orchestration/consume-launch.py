"""Reconsume existing approvals against retained arms; not new-report scoring."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
control = base / 'control'
expected = sys.argv[1]
summary = json.loads((base / 'retrieval/summary.json').read_bytes())
assert summary['control_commit'] == expected and len(summary['cases']) == 20
assert not summary['labels_consumed_by_predictor']
rows = []
for source_name, name in [('run-v2.py', 'consume-original.py'), ('extensions.py', 'consume-extensions.py')]:
    source = Path('/private/tmp/v018-clean-extensions.DGkhhJ') / source_name
    text = source.read_text()
    old = "EXPECTED = '42f1b7dfdb60b7a083202c8ba1e2cefbf3952332'"
    assert text.count(old) == 1
    target = base / name
    with target.open('x') as handle:
        handle.write(text.replace(old, 'EXPECTED = ' + repr(expected)))
    log = base / (name + '.log')
    with log.open('xb') as handle:
        result = subprocess.run([sys.executable, '-B', str(target)], cwd=control,
                                stdout=handle, stderr=subprocess.STDOUT)
    rows.append({'source': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                 'generated': name, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                 'returncode': result.returncode, 'replacement_count': 1})
    assert result.returncode == 0, str(log)
with (base / 'consumer-orchestration.json').open('x') as handle:
    handle.write(json.dumps({'consumer_commit': expected, 'entries': rows,
        'old_approved_facts_reused': True, 'new_retrieval_reports_scored': False,
        'new_human_approvals': 0, 'release_ready': False}, indent=2) + '\n')
print('EXISTING_APPROVALS_REUSED_QUALITY_STILL_BLOCKED', flush=True)
