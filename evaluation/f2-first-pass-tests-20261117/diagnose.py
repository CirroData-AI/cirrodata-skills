"""Check F2 feasibility from immutable reports, tree metadata and existing admission policy."""
import copy
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import time

from cirrodata_skills.test_clue_selection import select_clues
from cirrodata_skills.test_helper_clues import literal_helper_queries
from cirrodata_skills.sql_assertion_evidence import literal_queries

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-dir', type=Path, default=HERE,
                    help='new caller-owned output; existing results are never overwritten')
OUT = parser.parse_args().output_dir
OUT.mkdir(parents=True, exist_ok=True)
reads = []
started = time.monotonic()


def read(path):
    raw = path.read_bytes()
    reads.append({'path': str(path.relative_to(ROOT)), 'bytes': len(raw),
                  'sha256': hashlib.sha256(raw).hexdigest()})
    return json.loads(raw)


protocol = read(HERE / 'protocol.json')
for ref in protocol['bindings']:
    assert hashlib.sha256((ROOT / ref['path']).read_bytes()).hexdigest() == ref['sha256']
subprocess.run(['git', 'merge-base', '--is-ancestor', protocol['base_commit'], 'HEAD'],
               cwd=ROOT, check=True)
base = ROOT / 'evaluation/f1-cross-file-20261117'
candidate = read(base / 'candidate.json')
for name, digest in candidate['sha256'].items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
cid = protocol['target_case']
report = read(base / 'checks/indexes-replay/replay/reports' / (cid + '.report.json'))
baseline = read(base / 'comparison.json')
label = next(row['structured_label'] for row in read(ROOT /
    'evaluation/evidence/0.18.0/rescore-decisions-20261113-v1/quality/consumption.json')['cases']
    if row['case_id'] == cid)
assert len(label['responsibility_groups']) == 1
fragment_base = ROOT / 'evaluation/h1-unbound-helper-20261117/followup/final/workspace/runs' / cid / 'investigation-v2'
suite = read(fragment_base / '0002.json')['fragments'][0]
helper = read(fragment_base / '0004.json')['fragments'][0]
comparator = read(fragment_base / '0005.json')['fragments'][0]
for f in (suite, helper, comparator):
    assert hashlib.sha256(f['text'].encode()).hexdigest() == f['excerpt_sha256']
assert suite['path'] in label['responsibility_groups'][0]['required_companions']
assert suite['blob_id'] == label['source_blobs'][suite['path']]
deferred = next(row for row in report['budget']['deferred_test_fragments']['candidates']
                if row['path'] == suite['path'])
assert deferred['blob_id'] == suite['blob_id']
repo = '/Users/kingstar158/workspace/doris/v018-baselines/src-31'
command = ['git', '--no-replace-objects', '-C', repo, 'ls-tree', '-l', '-z',
           report['baseline_commit'], '--', suite['path'], helper['path'], comparator['path']]
raw = subprocess.check_output(command)
sizes = {}
for entry in raw.split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, blob, size = meta.split()
    assert mode == b'100644' and kind == b'blob'
    sizes[name.decode()] = {'blob_id': blob.decode(), 'size_bytes': int(size)}
for f in (suite, helper, comparator):
    assert sizes[f['path']]['blob_id'] == f['blob_id']
blobs = [sizes[f['path']]['size_bytes'] for f in (suite, helper, comparator)]
limit = protocol['first_pass']['max_blob_bytes']
total = protocol['first_pass']['max_source_bytes']
helper_clues = literal_helper_queries(suite['text'], lambda sql: 'split_by_string' in sql)
qt_clues = literal_queries(suite['text'], predicate=lambda sql: 'split_by_string' in sql)
assert helper_clues['candidates'] and not helper_clues['static_qt_queries'] and not qt_clues['queries']
proposed = {'path': suite['path'], 'blob_id': suite['blob_id'], 'kind': 'test',
            'inspection_status': 'deferred_budget', 'symbol_evidence': [],
            'sql_assertion_evidence': [], 'static_assertion_links': [], 'operation_evidence': {}}
selected, rejected = select_clues(copy.deepcopy(report['files']) + [proposed], 11)
assert suite['path'] not in {row['path'] for row in selected}
rejection = next(row for row in rejected if row['path'] == suite['path'])
assert 'no_source_symbol_assertion_or_bound_sql_golden' in rejection['reasons']
assert any(row['path'].endswith('/test_split_by_string.groovy') for row in selected)
guards = {'suite_larger_than_single_blob': blobs[0] > limit,
          'helper_declaration_after_supported_prefix': helper['offset'] >= limit,
          'suite_plus_full_helper_exceeds_total': blobs[0] + blobs[1] > total,
          'three_blobs_exceed_total': sum(blobs) > total,
          'discovered_test_has_explicit_deferred_request': True,
          'metadata_only_test_rejected_by_existing_admission': True,
          'observed_helper_calls_are_not_direct_qt_golden_links': True,
          'existing_assertion_positive_control_retained': True}
assert all(guards.values())
product_paths = ['cirrodata_skills', 'scripts', 'schemas', 'skills', 'knowledge-map',
                 'Makefile', 'pyproject.toml', 'VERSION']
assert not subprocess.check_output(['git', 'diff', protocol['base_commit'], '--', *product_paths], cwd=ROOT)
current = next(row for row in baseline['cases'] if row['case_id'] == cid)
result = {'format': 'f2-first-pass-feasibility/v1', 'base_commit': protocol['base_commit'],
          'baseline_behavior_snapshot': candidate['commit'], 'Doris_baseline': report['baseline_commit'],
          'protocol_sha256': hashlib.sha256((HERE / 'protocol.json').read_bytes()).hexdigest(),
          'checks': guards, 'feasible_under_unchanged_read_and_admission_contracts': False,
          'decision': 'stop_before_product_edits_no_behavior_candidate',
          'cause': 'already discovered; oversized first-pass test plus out-of-prefix non-qt helper, not missing name/priority',
          'tree_metadata_command': command, 'tree_metadata_sha256': hashlib.sha256(raw).hexdigest(),
          'blob_sizes': sizes, 'suite_and_helper_full_bytes': blobs[0] + blobs[1],
          'suite_helper_comparator_full_bytes': sum(blobs),
          'single_blob_cap': limit, 'source_cap': total,
          'suite_excerpt': {k: suite[k] for k in ('path', 'blob_id', 'offset', 'line_start', 'excerpt_sha256')},
          'helper_excerpt': {k: helper[k] for k in ('path', 'blob_id', 'offset', 'line_start', 'excerpt_sha256')},
          'counterfactual_scope': 'pure selection-policy check, not a new Doris prediction or scoring run',
          'metadata_only_admission': rejection, 'helper_clue_count': len(helper_clues['candidates']),
          'helper_qt_links': len(helper_clues['static_qt_queries']), 'direct_qt_queries': len(qt_clues['queries']),
          'preserved_baseline_score': current['candidate'], 'first_pass_score_backfilled': False,
          'source_body_completion': False, 'assertion_coverage': 'unreviewed',
          'required_test_authority': False, 'runtime_verified': False,
          'new_Doris_source_bytes': 0, 'new_predictions': 0, 'new_behavior_snapshots': 0,
          'product_files_unchanged': True, 'release_ready': False,
          'finished_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
for name, value in [('diagnosis.json', result), ('execution-costs.json', {
        'format': 'f2-diagnostic-costs/v1', 'new_Doris_git_source_bytes': 0,
        'new_Doris_cache_bytes': 0, 'new_Doris_predictions': 0, 'new_indexes': 0,
        'tree_metadata_bytes_returned': len(raw), 'checker_json_read_bytes': sum(r['bytes'] for r in reads),
        'checker_json_reads': reads, 'checker_elapsed_seconds': time.monotonic() - started,
        'unmeasured': ['interactive archived-report inspections before this checker',
                       'hash verification and complete filesystem IO'],
        'scope': 'frozen artifact inspection and metadata only; no source/Git bodies or cached bodies replayed into a predictor'})]:
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
print(json.dumps({k: result[k] for k in ('decision', 'suite_and_helper_full_bytes',
    'suite_helper_comparator_full_bytes', 'checks', 'new_predictions', 'product_files_unchanged')}, ensure_ascii=False))
