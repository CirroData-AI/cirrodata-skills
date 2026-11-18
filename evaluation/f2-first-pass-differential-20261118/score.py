"""Compare the frozen standard report and the opt-in initial evidence projection."""
import argparse
import copy
import hashlib
import json
from fractions import Fraction
from pathlib import Path

from cirrodata_skills.file_roles import is_test_path
from evaluation.investigation_scoring import bound_test_evidence, score_separated


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    stage = Path(__file__).resolve().parent
    root = stage.parents[1]
    protocol = load(stage / 'protocol.json')
    candidate = load(stage / 'candidate.json')
    assert sha(stage / 'protocol.json') == candidate['protocol_sha256']
    assert sha(stage / 'operator.py') == candidate['operator_sha256']
    for path, digest in protocol['bindings'].items():
        assert sha(root / path) == digest
    summary = load(args.replay / 'summary.json')
    assert summary['control_commit'] == candidate['commit']
    assert summary['labels_consumed_by_predictor'] is False
    for item in load(args.replay / 'inventory.json')['files']:
        assert sha(args.replay / item['path']) == item['sha256']
    locked = {r['case_id']: r for r in load(root / 'evaluation/release-gap-20261116/input-lock.json')['cases']}
    assert len(summary['cases']) == 20 and {r['case_id'] for r in summary['cases']} == set(locked)
    previous = root / 'evaluation/f345-navigation-20261117/checks/indexes-replay/replay/reports'
    f1 = load(root / 'evaluation/f1-cross-file-20261117/comparison.json')
    original = {r['case_id']: r for r in f1['cases']}
    consumption = root / 'evaluation/evidence/0.18.0/rescore-decisions-20261113-v1/quality/consumption.json'
    labels = {r['case_id']: copy.deepcopy(r['structured_label']) for r in load(consumption)['cases']
              if r.get('structured_label')}
    receipt = root / 'evaluation/r1-context-review-20261117/returns-gaotianpeng-v1/result.v1.json'
    review = load(receipt)
    label = labels[review['case_id']]
    for item in review['items']:
        if item['classification'] != 'insufficient':
            label['source_blobs'][item['path']] = item['blob_id']
            key = 'relevant_context_paths' if item['classification'] == 'relevant' else 'unrelated_paths'
            if item['path'] not in label[key]:
                label[key].append(item['path'])
    counts = {'known': 0, 'contexts': 0, 'unknown': 0, 'hits': 0, 'new_unknown': 0}
    compared = []; costs = []; lost = []; gained = []
    for case in summary['cases']:
        cid = case['case_id']
        path = args.replay / 'reports' / (cid + '.report.json')
        report = load(path)
        assert case['report_sha256'] == sha(path)
        assert case['input_sha256'] == locked[cid]['input_sha256']
        assert report['baseline_commit'] == locked[cid]['baseline']
        old = load(previous / path.name)
        lane = report['budget'].pop('first_pass_differential')
        assert report['files'] == old['files'], cid
        for key in ('inspected_bytes', 'inspected_files', 'golden_files', 'golden_bytes',
                    'total_search_probes', 'hypothesis_schedule', 'helper_declaration_catalog'):
            assert report['budget'][key] == old['budget'][key], (cid, key)
        assert not any(report[k] for k in ('required_tests', 'allowed_files', 'allowed_test_files',
                                           'automatic_mutation_authorized'))
        for key, limit in protocol['extension_limits'].items():
            assert lane[key] == limit
        reads = lane['reads']
        assert lane['read_bytes'] == sum(r['length'] for r in reads) <= lane['max_bytes']
        assert len(reads) <= lane['max_blob_reads']
        assert len({r['path'] for r in reads}) == len(reads)
        assert all(0 < r['length'] <= lane['max_blob_bytes'] for r in reads)
        assert len(lane['attempts']) <= lane['max_suite_candidates'] and lane['metadata_lookups'] <= 12
        assert len(lane['evidence']) <= 1 and not (lane['required_test_authority'] or lane['automatic_execution'])
        added = []
        for e in lane['evidence']:
            assert e['suite_read'] in reads and all(e[k]['read'] in reads for k in ('helper', 'executor', 'comparator'))
            assert (e['path'], e['blob_id']) == (e['suite_read']['path'], e['suite_read']['blob_id'])
            assert e['runtime_dispatch'] == 'not_verified' and e['defect_coverage'] == 'unreviewed'
            assert e['required_test_authority'] is False and is_test_path(e['path'])
            assert e['path'] not in {f['path'] for f in report['files']}
            added.append({'path': e['path'], 'blob_id': e['blob_id'], 'kind': 'test'})
        assert len(report['files']) + len(added) <= report['budget']['max_files']
        costs.append({'case_id': cid, 'ordinary_bytes': report['budget']['inspected_bytes'],
                      'extra_source_bytes': lane['read_bytes'], 'extra_reads': len(reads),
                      'extra_tree_lookups': lane['metadata_lookups'], 'extra_context': added})
        if cid not in original:
            continue
        label = labels[cid]
        context = [{**f, 'kind': 'test' if is_test_path(f['path']) else 'source'} for f in report['files']]
        score = score_separated(label, {'context': context + added, 'test_evidence': bound_test_evidence(context)},
                                5, role_classifier=is_test_path)
        previous_hit = original[cid]['candidate']['complete_responsibility_hit']
        current_hit = score['complete_responsibility_hit']
        if previous_hit and not current_hit:
            lost.append(cid)
        if current_hit and not previous_hit:
            gained.append(cid)
        known = set(label['source_blobs']) | set(label['relevant_context_paths']) | set(label['unrelated_paths'])
        unknown = sum(f['path'] not in known for f in context + added)
        counts['known'] += score['unrelated_files']
        counts['contexts'] += score['context_files']
        counts['unknown'] += unknown
        counts['hits'] += current_hit
        counts['new_unknown'] += sum(f['path'] not in known for f in added)
        compared.append({'case_id': cid, 'original_complete': previous_hit, 'extended_complete': current_hit,
                         'test_evidence': score['necessary_test_evidence_hit'], 'unknown_context': unknown,
                         'added': added})
    previous_counts = f1['first_pass']
    total = counts['contexts']
    baseline_n = previous_counts['context_count']
    add_delta = Fraction(counts['known'] + counts['new_unknown'], total) - Fraction(previous_counts['known_unrelated'], baseline_n)
    shared_delta = max(0, Fraction(1, total) - Fraction(1, baseline_n)) * previous_counts['unclassified_context_count']
    upper_delta = add_delta + shared_delta
    upper = Fraction(counts['known'] + counts['unknown'], total)
    target = 'issue-64803-string-split-return'
    acceptance = not lost and target in gained and upper_delta <= 0 and upper <= Fraction(36, 84)
    result = {'candidate_commit': candidate['commit'], 'original_measurement_preserved': [8, 9],
              'experimental_extended_measurement': [counts['hits'], len(compared)], 'gained': gained, 'lost': lost,
              'noise': {'known_unrelated': counts['known'], 'contexts': total, 'unclassified': counts['unknown'],
                        'upper_fraction': [counts['known'] + counts['unknown'], total],
                        'paired_upper_delta': [upper_delta.numerator, upper_delta.denominator]},
              'extra_source_bytes_all20': sum(r['extra_source_bytes'] for r in costs),
              'extra_reads_all20': sum(r['extra_reads'] for r in costs), 'costs': costs, 'comparisons': compared,
              'accepted_as_opt_in_development_result': acceptance, 'original_gates_changed': False,
              'after_initial_reads_used': False, 'runtime_executed': False, 'independent_coverage': 'pending',
              'formal_quality_or_release_ready': False}
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({k: result[k] for k in ('experimental_extended_measurement', 'gained', 'lost', 'noise',
                       'extra_source_bytes_all20', 'accepted_as_opt_in_development_result')}))


if __name__ == '__main__':
    main()
