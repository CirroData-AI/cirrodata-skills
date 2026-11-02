import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from scripts.validate_artifact_contract import validate_path

source = BASE/'evidence'
summary = json.loads((source/'summary.json').read_bytes())
assert len(summary['cases']) == 15
assert all(c['outcome'] == 'report_produced' for c in summary['cases'])
for item in json.loads((source/'inventory.json').read_bytes())['files']:
    data = (source/item['path']).read_bytes()
    assert hashlib.sha256(data).hexdigest() == item['sha256'] and len(data) == item['size_bytes']
for path in source.glob('*.report.json'):
    assert validate_path(path, ROOT/'schemas')['status'] == 'pass'
    report = json.loads(path.read_bytes())
    assert not report['allowed_files'] and not report['allowed_test_files'] and not report['required_tests']
    assert report['automatic_mutation_authorized'] is False
old = json.loads((ROOT/'evaluation/evidence/0.18.0/old-control-0d6317b-v1/summary.json').read_bytes())
assert old['input_lock_sha256'] == summary['input_lock_sha256']
old_by_id = {c['case_id']:c for c in old['cases']}
comparison = []
for case in summary['cases']:
    prior = old_by_id[case['case_id']]
    assert case['input_sha256'] == prior['input_sha256'] and case['baseline_commit'] == prior['baseline_commit']
    comparison.append({'case_id':case['case_id'], 'old_status':prior.get('investigation_status', prior['outcome']),
                       'new_status':case['status'], 'correctness':'not_evaluated',
                       'relation_hits':case['relation_hits'], 'selected_files':case['selected_files']})
target = ROOT/'evaluation/evidence/0.18.0/clean-a4e2b9e-v2'
shutil.copytree(source, target)
for name in ('replay.py','replay.log','archive.py'):
    shutil.copyfile(BASE/name, target/name)
shutil.copyfile('/private/tmp/v018-date-fix-full.log', target/'test-610.log')
for name,path in [('test-609-first-failed.log','/private/tmp/v018-pre-replay-full.log'),
                  ('test-609-retry-passed.log','/private/tmp/v018-pre-replay-full-retry.log')]:
    shutil.copyfile(path,target/name)
(target/'comparison.json').write_text(json.dumps({'same_frozen_inputs':True, 'cases':comparison,
    'quality_acceptance':'blocked_pending_independent_labels_and_coverage', 'held_out_claim':False}, indent=2)+'\n')
(target/'provenance.json').write_text(json.dumps({'files':[{'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
    'size_bytes':p.stat().st_size} for p in sorted(target.iterdir()) if p.is_file()]},indent=2)+'\n')
print(json.dumps({'archive':str(target),'outcomes':summary['outcomes'],'report_contracts_passed':15},indent=2))
