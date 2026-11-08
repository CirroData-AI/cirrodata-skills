"""Derive exact missing coverage facts, without proposing or approving judgments."""
import argparse
import hashlib
import json
from pathlib import Path

from evaluation.investigation_arms import BoundReader
from evaluation.review_batches import COVERAGE, consume_batch


def coverage_gaps(consumption, quality, state):
    if ({r['case_id'] for r in consumption['cases']} != {r['case_id'] for r in quality['cases']} or
            consumption['quality_metrics_calculated'] or consumption['automatic_mutation_authorized'] or
            quality['release_ready']):
        raise ValueError('matching read-only blocked evaluation inputs required')
    outcomes = {r['case_id']: r for r in quality['cases']}
    rows = []
    for case in consumption['cases']:
        identity = {k: case[k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
        fields, proofs = {}, {}
        for key, fact in state['approved_facts'].items():
            if fact['subject']['case_id'] != case['case_id'] or not fact['field'].startswith('coverage:'):
                continue
            if fact['subject'] != identity:
                raise ValueError('coverage from another baseline/input cannot fill current gaps')
            field = fact['field'].split(':', 1)[1]
            if field not in COVERAGE or field in fields:
                raise ValueError('unknown or duplicate coverage fact')
            fields[field], proofs[field] = fact['value'], state['fact_approval_provenance'][key]
        missing = [k for k in COVERAGE if k not in fields]
        gaps = outcomes[case['case_id']]['gaps']
        role_approved = case['structured_label'] is not None
        action = ('none_case_scored' if not gaps else
            'missing_coverage_only' if set(gaps) == {'approved_coverage_required'} else
            'baseline_not_applicable_preserved' if 'baseline_not_applicable_retained' in gaps else
            'original_arm_unavailable_preserved' if 'original_contract_or_attempt_unavailable' in gaps else
            'investigation_or_case_judgment_unresolved')
        rows.append({**identity, 'cohort': outcomes[case['case_id']]['cohort'],
            'source_roles_already_verified': role_approved,
            'reapprove_verified_source_roles': False,
            'confirmed_coverage_fields': fields, 'coverage_approval_provenance': proofs,
            'missing_coverage_fields': missing, 'evaluation_gaps': gaps, 'action': action,
            'unknown_is_not_approval': True})
    return {'format': 'investigation-coverage-gap-audit/v1', 'cases': rows,
        'original_attempts': sum(r['cohort'] == 'original' for r in rows),
        'extension_attempts': sum(r['cohort'] == 'extension' for r in rows),
        'missing_coverage_only_case_ids': [r['case_id'] for r in rows if r['action'] == 'missing_coverage_only'],
        'new_human_approvals': 0, 'new_proposals': 0, 'quality_metrics_calculated': False,
        'allowed_files': [], 'required_tests': [], 'release_ready': False}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('packet', 'consumption', 'quality', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('batch', 'receipt'):
        parser.add_argument('--' + name, required=True, help='packet-relative path=SHA256')
    parser.add_argument('--repo', action='append', default=[])
    args = parser.parse_args()
    def ref(value):
        path, digest = value.rsplit('=', 1)
        return {'path': path, 'sha256': digest}
    state = consume_batch(BoundReader(args.packet), ref(args.batch),
        {k: Path(v) for k, v in (r.split('=', 1) for r in args.repo)}, ref(args.receipt))
    result = coverage_gaps(json.loads(args.consumption.read_bytes()), json.loads(args.quality.read_bytes()), state)
    result['bindings'] = {'consumption_sha256': sha(args.consumption), 'quality_sha256': sha(args.quality),
                          'batch': ref(args.batch), 'receipt': ref(args.receipt)}
    with args.output.open('x') as handle:
        handle.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'missing_coverage_only_case_ids': result['missing_coverage_only_case_ids'],
                      'output_sha256': sha(args.output), 'new_approvals': 0}))
