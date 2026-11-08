"""Seal same-input precision probes, without scoring unsigned context labels."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from evaluation.operators.archive_v018_business_development import diagnose, verify_inventory


ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def archive(source, output, log):
    verify_inventory(source)
    old = ROOT / 'evaluation/evidence/0.18.0/clean-5d18efb-v1'
    if sha(old / 'inventory.json') != 'c37912082f9d29e0972603dc4112a4b9ff7b227f2c2b78339304bc3438c02128':
        raise ValueError('original clean replay binding drift')
    verify_inventory(old)
    summary = read(source / 'summary.json')
    if len(summary['cases']) != 19 or summary['quality_metrics_calculated']:
        raise ValueError('all seventeen attempts and two semantic assets required')
    for relative, expected in summary['source_snapshot_sha256'].items():
        if sha(ROOT / relative) != expected:
            raise ValueError('development source changed during probe')
    # All current predictions are already sealed before any evaluator label is read.
    label_path = ROOT / ('evaluation/global-investigation-labels-v4/review-submissions/'
                         '2026-11-06-personal-import-v2/structured-labels.json')
    coverage_path = ROOT / ('evaluation/global-investigation-labels-v4/review-submissions/'
                            '2026-11-06-coverage-approved-v1/coverage.json')
    covered = {r['case_id'] for r in read(coverage_path)['cases']}
    labels = {r['case_id']: r for r in read(label_path)['cases'] if r['case_id'] in covered}
    comparisons = []
    for case in summary['cases']:
        cid = case['case_id']
        previous_path = old / ('semantic-assets' if case['asset_kind'] == 'existing_regression_semantic_scenario'
                               else 'investigation') / (cid + '.report.json')
        current_path = source / 'reports' / (cid + '.json')
        previous, current = read(previous_path), read(current_path)
        previous_contract = read(previous_path.with_name(cid + '.contract.json'))
        current_contract_path = source / 'workspace/runs' / current['run_id'] / 'repair-cycle-input.json'
        current_contract = read(current_contract_path)
        if (previous_contract['query'] != current_contract['query']
                or [r['sha256'] for r in previous_contract['evidence']] != [case['input_sha256']]
                or [r['sha256'] for r in current_contract['evidence']] != [case['input_sha256']]
                or previous['input_sha256'] != sha(previous_path.with_name(cid + '.contract.json'))
                or current['input_sha256'] != sha(current_contract_path)):
            raise ValueError('exact frozen input/query/contract binding drift')
        for key in ('max_files', 'max_terms', 'max_inspected_files', 'max_blob_bytes', 'max_source_bytes'):
            if previous['budget'][key] != current['budget'][key]:
                raise ValueError('source budget drift')
        if previous['baseline_commit'] != current['baseline_commit']:
            raise ValueError('source baseline drift')
        for report in (previous, current):
            if any(report[key] for key in ('allowed_files', 'allowed_test_files', 'required_tests',
                                           'automatic_mutation_authorized')):
                raise ValueError('investigation cannot authorize edits or tests')
        before, after = ({r['path'] for r in report['files']} for report in (previous, current))
        row = {'case_id': cid, 'frozen_input_sha256': case['input_sha256'],
            'baseline_commit': case['baseline_commit'], 'same_frozen_input_from_existing_probe': True,
            'same_query_and_evidence_digest_verified_from_both_contracts': True,
            'same_source_budgets': True, 'permissions_empty': True,
            'previous_report_sha256': sha(previous_path), 'current_report_sha256': sha(current_path),
            'removed_paths': sorted(before - after), 'added_paths': sorted(after - before),
            'previous_status': previous['status'], 'current_status': current['status']}
        if cid in labels:
            row['approved_source_roles_only'] = {
                'previous_necessary_group_present': diagnose(previous, labels[cid])['complete_necessary_group_in_top5_parent_proxies'],
                'current_necessary_group_present': diagnose(current, labels[cid])['complete_necessary_group_in_top5_parent_proxies'],
                'approval_payload_sha256': labels[cid]['human_approval']['approved_payload_sha256'],
                'new_context_classification_used': False}
        comparisons.append(row)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source, output / 'probe')
    shutil.copyfile(log, output / 'replay.log')
    shutil.copyfile(Path(__file__), output / 'archive.py')
    write(output / 'comparison.json', {'status': 'development_probe_not_clean_commit_acceptance',
        'previous_control_commit': '5d18efb224fcf1652fc15809dafbe90a014e0886',
        'source_labels_sha256': sha(label_path), 'source_coverage_sha256': sha(coverage_path),
        'predictions_frozen_before_evaluator_reads': True, 'new_pending_labels_used_for_scoring': False,
        'quality_metrics_calculated': False, 'runtime_executed': False, 'held_out_claim': False,
        'release_ready': False, 'automatic_mutation_authorized': False, 'cases': comparisons})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'cases': len(comparisons), 'members': verify_inventory(output),
            'inventory_sha256': sha(output / 'inventory.json'), 'formal_quality_scored': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--log', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(archive(args.source, args.output, args.log)))
