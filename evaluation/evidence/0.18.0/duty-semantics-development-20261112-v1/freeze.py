"""Archive dirty-control evidence and one pending incremental review handoff."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
TMP = Path('/private/tmp')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def verify(directory):
    inventory = json.loads((directory / 'inventory.json').read_bytes())
    for row in inventory['files']:
        path = directory / row['path']
        if path.stat().st_size != row['size_bytes'] or sha(path) != row['sha256']:
            raise ValueError('sealed evidence drift: ' + str(path))


def freeze(output):
    output.mkdir(parents=True, exist_ok=False)
    def copy(path, relative):
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    def ref(relative):
        return {'path': relative, 'sha256': sha(output / relative)}
    final = TMP / 'v018-duty-semantics-development-20261112-v5'
    latest = json.loads((final / 'summary.json').read_bytes())
    if len(latest['cases']) != 20 or latest['labels_consumed']:
        raise ValueError('complete label-free arm required before review handoff')
    for path, digest in latest['product_source_sha256'].items():
        if sha(ROOT / path) != digest:
            raise ValueError('product changed after frozen development arm')
    log = TMP / 'v018-duty-semantics-full-tests-20261112-v5.log'
    if 'Ran 1070 tests' not in log.read_text() or '\nOK\n' not in log.read_text():
        raise ValueError('final full tests not complete or not passing')
    predecessors = ['clean-426eb36-type-helper-v1', 'inherited-helper-development-20261111-v1']
    prior = {}
    for name in predecessors:
        directory = ROOT / 'evaluation/evidence/0.18.0' / name
        verify(directory)
        prior[name] = sha(directory / 'inventory.json')
    for round_id in (1, 2, 3, 4, 5):
        source = TMP / ('v018-duty-semantics-development-20261112-v' + str(round_id))
        if round_id >= 3:
            verify(source)
        shutil.copytree(source, output / ('round-v' + str(round_id)))
        copy(TMP / ('v018-duty-semantics-full-tests-20261112-v' + str(round_id) + '.log'),
             'logs/tests-v' + str(round_id) + '.log')
    for number in (1, 2, 3):
        source = TMP / ('v018-duty-semantics-actions-20261112-v' + str(number))
        data = json.loads((source / 'summary.json').read_bytes())
        if data['quality_metrics_calculated'] or data['new_permissions']:
            raise ValueError('explicit reads must remain inconclusive and non-authorizing')
        shutil.copytree(source, output / ('actions-v' + str(number)))
    for number in (1, 2, 3):
        shutil.copytree(TMP / ('v018-duty-source-review-20261112-v' + str(number)),
                        output / ('source-review-v' + str(number)))
    verify(output / 'source-review-v3')
    for branch, source in [('31', TMP / 'v018-comparator-semantics-31-20261111-v1'),
                           ('41', TMP / 'v018-comparator-semantics-41-20261112-v1')]:
        report = json.loads((source / 'report.json').read_bytes())
        if report['status'] != 'passed' or len(report['passed_checks']) != 16:
            raise ValueError('exact-source comparator checks not passing')
        for blob in report['source_blobs']:
            if sha(source / 'source' / Path(blob['path']).name) != blob['sha256']:
                raise ValueError('comparator source drift')
        if report['operator_sha256'] != sha(ROOT / 'evaluation/operators/probe_framework_comparator.py'):
            raise ValueError('comparator operator drift')
        shutil.copytree(source, output / ('comparator-' + branch))
    for name in ('31', '41', '40', 'auth40', 'authmaster', 'storage'):
        copy(TMP / ('v018-supertype-index-' + name + '-20261112') / 'summary.json',
             'indexes/' + name + '-summary.json')
    metadata = []
    for name in ('31', '41', '40', 'auth40', 'authmaster', 'storage'):
        path = TMP / ('v018-supertype-index-' + name + '-20261112') / 'relations.jsonl'
        with path.open('rb') as stream:
            count = sum(bool(line.strip()) for line in stream)
        metadata.append({'index': name, 'relations_bytes': path.stat().st_size,
                         'relations_records': count, 'relations_sha256': sha(path)})
    save(output / 'indexes/metadata-read-audit.json', {'indexes': metadata,
        'max_bytes': 64 * 1024 * 1024, 'max_records': 100000, 'max_record_bytes': 1024 * 1024,
        'source_and_question_budgets_unchanged': True})
    for name in ('v018-duty-semantics-gates-20261112.log', 'v018-interface-navigation-targeted-20261112.log'):
        copy(TMP / name, 'logs/' + name)
    for path in latest['product_source_sha256']:
        copy(ROOT / path, 'implementation/' + path)
    for path in sorted((ROOT / 'tests').glob('test_*.py')):
        if path.name in ('test_java_state_navigation.py', 'test_java_supertype_clauses.py',
                         'test_groovy_body_navigation.py', 'test_relation_read_bounds.py',
                         'test_interface_navigation_only.py', 'test_helper_fragment_review.py',
                         'test_inherited_call_candidates.py'):
            copy(path, 'implementation/tests/' + path.name)
    for path in ('scripts/build_repo_index.py', 'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md'):
        copy(ROOT / path, 'implementation/' + path)
    for name in ('probe_framework_comparator.py', 'probe_framework_comparator.groovy',
                 'freeze_v018_duty_source_review.py', 'exercise_v018_written_reads.py'):
        copy(ROOT / 'evaluation/operators' / name, 'implementation/operators/' + name)
    copy(Path(__file__), 'freeze.py')
    old_quality = ROOT / 'evaluation/evidence/0.18.0/clean-426eb36-type-helper-v1/quality/quality.json'
    copy(old_quality, 'review-handoff/prior-formal-quality.json')
    copy(ROOT / 'evaluation/evidence/0.18.0/historical-domain-duties-v2/domain-duties.json',
         'review-handoff/existing-domain-duties-reference.json')
    quality = json.loads(old_quality.read_bytes())
    handoff = {'format': 'investigation-evidence-review-handoff/v1',
        'purpose': 'new_or_disputed_evidence_only_not_an_approval_receipt',
        'previous_approved_source_facts': 'retained_without_re_signing',
        'new_source_chains': ref('source-review-v3/summary.json'),
        'comparator_components': [ref('comparator-31/report.json'), ref('comparator-41/report.json')],
        'existing_domain_duties': {
            'original_repository_directory': 'evaluation/evidence/0.18.0/historical-domain-duties-v2',
            'original_inventory_sha256': sha(ROOT / 'evaluation/evidence/0.18.0/historical-domain-duties-v2/inventory.json'),
            'snapshot': ref('review-handoff/existing-domain-duties-reference.json'),
            'source_reference_base': 'original_repository_directory_not_snapshot_directory'},
        'prior_quality': ref('review-handoff/prior-formal-quality.json'),
        'prior_formal_gaps_not_current_arm_scores': [
            {'case_id': row['case_id'], 'gaps': row['gaps'],
             'unclassified_context_paths': row.get('unclassified_context_paths', [])}
            for row in quality['cases'] if row['gaps']],
        'new_frozen_arm': ref('round-v5/summary.json'),
        'scope_limits': ['No new independent receipt exists; do not manufacture reviewer declarations.',
            'Source observations do not assert runtime localization or necessary companion roles.',
            'Storage remains unscorable without actual independent responsibility/context/coverage judgments.',
            'New or disputed context/coverage judgments may be confirmed once; old exact facts require no re-sign.',
            'This handoff cannot be consumed as approved labels or Manifest authorization.']}
    raw = json.dumps(handoff, sort_keys=True, separators=(',', ':')).encode('utf-8')
    save(output / 'review-handoff/pending.json', {'status': 'pending', 'human_approval': None,
        'canonical_serialization': 'UTF-8 JSON ensure_ascii=True sort_keys=True separators=(comma,colon); hash payload only; same as evaluation.review_consumption.payload_digest',
        'payload_sha256': hashlib.sha256(raw).hexdigest(), 'payload': handoff})
    save(output / 'failures.json', {'preserved': [
        {'artifact': 'round-v1', 'reason': '4.x full interface metadata exceeded the former 32 MiB relation limit'},
        {'artifact': 'round-v2', 'reason': 'strict schema rejected the attempted metadata_read_bounds field; field removed, schema not relaxed'},
        {'artifact': 'logs/tests-v2.log', 'reason': 'same rejected field caused 31 errors and 5 failures; final run is separate'},
        {'artifact': 'round-v3', 'reason': 'seven initial order/cost changes; interface edges donated unwanted discovery relevance'},
        {'artifact': 'round-v4', 'reason': 'three initial order/cost changes remain; interface parents could still reenter through body companion expansion'},
        {'artifact': 'source-review-v1', 'reason': 'analyst assumed an incorrect PlanPreprocessor package; exact Git lookup refused'},
        {'artifact': 'source-review-v2', 'reason': 'analyst assumed checkTblPriv in SHOW/EXPLAIN; exact source anchor refused'}]})
    save(output / 'binding.json', {'classification': 'uncommitted_development_not_formal_acceptance',
        'control_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
        'product_source_sha256': latest['product_source_sha256'], 'tests': 1070,
        'investigation_attempts': 20, 'indexes_rebuilt': 6,
        'same_initial_path_order': sum(r['path_order_same'] for r in latest['cases']),
        'same_initial_source_bytes': sum(r['source_bytes'] == r['prior_source_bytes'] for r in latest['cases']),
        'comparator_checks_per_branch': 16, 'independent_labels_added': 0,
        'new_permissions': [], 'quality_metrics_calculated': False, 'release_ready': False,
        'doris_sql_or_services_executed': False, 'predecessor_inventories': prior})
    save(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    verify(output)
    print('DEVELOPMENT_ARCHIVED', len(json.loads((output / 'inventory.json').read_bytes())['files']), sha(output / 'inventory.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    freeze(parser.parse_args().output)
