"""Cross-check whole historical cached bodies for diagnosis, never predictor inputs."""
import hashlib
import argparse
import json
from pathlib import Path

from cirrodata_skills.source_clues import source_clues
from cirrodata_skills.sql_assertion_evidence import literal_queries
from cirrodata_skills.test_helper_clues import literal_helper_queries

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-dir', type=Path, default=HERE,
                    help='new caller-owned output; existing results are never overwritten')
OUT = parser.parse_args().output_dir
OUT.mkdir(parents=True, exist_ok=True)
prior = ROOT / 'evaluation/h1-unbound-helper-20261117'
base = prior / 'followup/final/workspace/runs/issue-64803-string-split-return/investigation-v2'
manifest = {name: digest for digest, name in (line.split(None, 1)
            for line in (prior / 'SHA256SUMS').read_text().splitlines())}
reads = []
bodies = {}
fragments = {}
for number in ('0002', '0004', '0005'):
    report = json.loads((base / (number + '.json')).read_text())
    f = report['fragments'][0]
    fragments[number] = f
    path = base / 'blobs' / f['blob_id']
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == manifest[str(path.relative_to(prior))]
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == f['blob_id']
    assert raw[f['offset']:f['offset'] + f['length']].decode() == f['text']
    reads.append({'path': str(path.relative_to(ROOT)), 'size_bytes': len(raw),
                  'sha256': digest, 'blob_id': f['blob_id'],
                  'historical_read_already_charged': True, 'diagnostic_read_charged_separately': True})
    bodies[number] = raw.decode()
text = bodies['0002']
qt = literal_queries(text, predicate=lambda sql: 'split_by_string' in sql)
helpers = literal_helper_queries(text, lambda sql: 'split_by_string' in sql)
clues = source_clues(text, ['split_by_string'], test=True)
assert qt['queries'] == []
assert helpers['candidates'] and helpers['static_qt_queries'] == []
assert not any(row['kind'] == 'assertion_reference' for row in clues)
result = {'format': 'f2-whole-archived-body-crosscheck/v1',
    'scope': 'diagnostic only, no prediction/cache preloading or first-pass scoring',
    'exact_git_blobs_and_archived_hashes_verified': True,
    'full_suite_direct_relevant_qt_queries': len(qt['queries']),
    'full_suite_static_helper_qt_links': len(helpers['static_qt_queries']),
    'full_suite_observed_helper_clues': len(helpers['candidates']),
    'helper_clues_truncated': helpers['truncated'],
    'native_assertion_reference_found': False,
    'first64KiB_contains_query_calls': 'split_by_string' in text.encode()[:65536].decode(errors='replace'),
    'helper_declaration_begins_after64KiB': fragments['0004']['offset'] >= 65536,
    'archived_blob_diagnostic_read_bytes': sum(row['size_bytes'] for row in reads),
    'new_Doris_git_source_bytes': 0, 'new_investigation_cache_requests': 0,
    'frozen_predictions_rerun': 0, 'first_pass_backfill': False, 'reads': reads}
with (OUT / 'whole-body-crosscheck.json').open('x') as stream:
    json.dump(result, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print(json.dumps({key: value for key, value in result.items() if key != 'reads'}, ensure_ascii=False))
