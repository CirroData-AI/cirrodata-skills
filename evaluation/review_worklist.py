"""Prepare rank-blind, evaluator-only role review work; never manufacture labels."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from evaluation.review_consumption import consume_reviews, digest, paths
from cirrodata_skills.repair_cycle_bootstrap import sha256_object


def prepare_worklist(packet_root, summary_path, summary_sha256, prediction_root,
                     manifest_path, manifest_sha256):
    """Bind every attempt, including unsupported and still-unreviewed cases.

    Context paths are sorted, not ranked, and are explicitly unclassified. Citation
    roles describe an analyst's claim, not necessary-file or unrelated labels.
    """
    packet_root, prediction_root = Path(packet_root).resolve(), Path(prediction_root).resolve()
    bindings = {}

    def read(root, path, expected, *, raw_bytes=False):
        path = Path(path).absolute()
        if (path.is_symlink() or not path.resolve().is_relative_to(root)
                or path.stat().st_size > 4194304):
            raise ValueError('bounded in-root review material required')
        raw = path.read_bytes()
        if digest(raw) != expected:
            raise ValueError('review material hash drift')
        if path in bindings and bindings[path] != expected:
            raise ValueError('review material changed between reads')
        bindings[path] = expected
        return raw if raw_bytes else json.loads(raw)

    consumption = consume_reviews(packet_root, summary_path, summary_sha256)
    summary = read(packet_root, summary_path, summary_sha256)
    packet = read(packet_root, packet_root / 'review-packet.json', summary['packet_sha256'])
    cases = {case['case_id']: case for case in packet['cases']}
    manifest = read(packet_root, manifest_path, manifest_sha256)
    if (set(manifest) != {'format', 'control_commit', 'reports'}
            or manifest['format'] != 'investigation-review-context-inputs/v1'
            or not isinstance(manifest['control_commit'], str)
            or len(manifest['control_commit']) != 40
            or any(c not in '0123456789abcdef' for c in manifest['control_commit'])):
        raise ValueError('review context manifest invalid')
    if not isinstance(manifest['reports'], dict) or set(manifest['reports']) != set(cases):
        raise ValueError('complete attempt inventory required, not only supported cases')
    rows = []
    for result in consumption['cases']:
        cid = result['case_id']
        ref = manifest['reports'][cid]
        if not isinstance(ref, dict) or set(ref) != {'path', 'sha256', 'contract', 'input'}:
            raise ValueError('explicit report path/hash required')
        paths([ref['path']])
        report = read(prediction_root, prediction_root / ref['path'], ref['sha256'])
        for key in ('contract', 'input'):
            if not isinstance(ref[key], dict) or set(ref[key]) != {'path', 'sha256'}:
                raise ValueError('explicit archived contract/input binding required')
            paths([ref[key]['path']])
        contract = read(prediction_root, prediction_root / ref['contract']['path'], ref['contract']['sha256'])
        raw_input = read(prediction_root, prediction_root / ref['input']['path'],
                         ref['input']['sha256'], raw_bytes=True)
        binding = {key: contract[key] for key in (
            'run_id', 'workspace', 'run_dir', 'input_root', 'query', 'repository', 'evidence',
            'allowed_read_roots', 'source_policy')}
        if (contract.get('schema_version') != 'cirrodata.repair-cycle-input/v1'
                or contract.get('status') != 'ready'
                or contract.get('binding_sha256') != sha256_object(binding)
                or contract['source_policy'] != {'filesystem_discovery_allowed': False,
                    'prior_run_used': False, 'prior_candidate_used': False, 'historical_fix_used': False}
                or contract['repository']['base_sha'] != result['baseline_commit']
                or contract['repository']['head_sha'] != result['baseline_commit']
                or len(contract['evidence']) != 1
                or contract['evidence'][0]['sha256'] != result['input_sha256']
                or ref['input']['sha256'] != result['input_sha256']
                or contract['evidence'][0]['size'] != len(raw_input)):
            raise ValueError('archived contract/raw input binding drift')
        if (report.get('schema_version') not in ('cirrodata.localization-investigation/v1',
                                               'cirrodata.localization-investigation/v2')
                or report.get('baseline_commit') != result['baseline_commit']
                or report.get('run_id') != contract['run_id']
                or report.get('input_sha256') != ref['contract']['sha256']):
            raise ValueError('frozen prediction input/baseline drift')
        if (report.get('mode') != 'investigation_only'
                or any(report.get(key) != [] for key in
                       ('allowed_files', 'allowed_test_files', 'required_tests'))
                or report.get('automatic_mutation_authorized') is not False):
            raise ValueError('investigation permissions must remain empty')
        selected = report.get('files')
        if not isinstance(selected, list) or len(selected) > 128:
            raise ValueError('bounded frozen context required')
        paths([item['path'] for item in selected])
        context = []
        for item in sorted(selected, key=lambda item: item['path']):
            blob = item.get('blob_id')
            if (not isinstance(blob, str) or len(blob) != 40
                    or any(c not in '0123456789abcdef' for c in blob)
                    or item.get('editable') is not False):
                raise ValueError('read-only exact context blob required')
            context.append({'path': item['path'], 'blob_id': blob, 'classification': 'unreviewed'})
        case = cases[cid]
        citations = []
        for cite in case['citations']:
            paths([cite['path']])
            citations.append({key: cite[key] for key in
                              ('path', 'blob_id', 'start_line', 'end_line', 'excerpt_sha256', 'claim')})
        template = None
        if result['consumption_status'] == 'structured_label_required':
            # Null is intentional: even an empty role list needs a human decision.
            template = {key: result[key] for key in ('case_id', 'baseline_commit', 'input_sha256')}
            template.update(responsibility_groups=None, relevant_context_paths=None,
                            unrelated_paths=None, source_blobs=None, human_approval=None)
        rows.append({key: result[key] for key in
                     ('case_id', 'reviewer', 'independent_review', 'decision', 'consumption_status')}
                    | {'prediction_status': report['status'], 'prediction_sha256': ref['sha256'],
                       'baseline_commit': result['baseline_commit'], 'input_sha256': result['input_sha256'],
                       'contract_sha256': ref['contract']['sha256'],
                       'unclassified_context': context, 'analyst_source_citations': citations,
                       'citation_is_role_approval': False, 'structured_label_template': template})
    for path, expected in bindings.items():
        if path.is_symlink() or digest(path.read_bytes()) != expected:
            raise ValueError('review material changed during preparation')
    return {'format': 'investigation-review-worklist/v1', 'status': 'pending_human_role_review',
            'summary_sha256': summary_sha256, 'prediction_manifest_sha256': manifest_sha256,
            'prediction_control_commit': manifest['control_commit'], 'cases': rows,
            'total_attempts': len(rows), 'independent_responses': consumption['independent_responses'],
            'structured_reviews_required': sum(row['structured_label_template'] is not None for row in rows),
            'classification_order': 'path_sorted_not_prediction_rank',
            'source_selection': 'post_prediction_analyst_assisted_not_held_out',
            'quality_metrics_calculated': False, 'responsibility_recall': None,
            'unrelated_context_fraction': None, 'allowed_files': [], 'required_tests': [],
            'prediction_input': False, 'automatic_mutation_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet-root', type=Path, required=True)
    parser.add_argument('--summary', type=Path, required=True)
    parser.add_argument('--summary-sha256', required=True)
    parser.add_argument('--prediction-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--manifest-sha256', required=True)
    args = parser.parse_args()
    print(json.dumps(prepare_worklist(args.packet_root, args.summary, args.summary_sha256,
          args.prediction_root, args.manifest, args.manifest_sha256), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
