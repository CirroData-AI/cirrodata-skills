"""Explicit historical input registration, never inferred labels or cohort pooling."""
import json
from pathlib import Path
import re

from evaluation.investigation_readiness import git
from evaluation.review_consumption import digest, payload_digest, validate_source_payload


def load_extensions(reader, reference, existing, repositories):
    data = reader.read(reference)
    if (set(data) != {'format', 'classification', 'cases'} or
            data['format'] != 'investigation-extension-inventory/v1' or
            data['classification'] != 'historical_development_not_held_out' or
            not isinstance(data['cases'], list) or not 1 <= len(data['cases']) <= 32):
        raise ValueError('bounded historical extension registration required')
    result = {}
    for row in data['cases']:
        if (set(row) != {'case_id', 'baseline_commit', 'input'} or
                not isinstance(row['case_id'], str) or not re.fullmatch(r'[\w.-]{1,128}', row['case_id']) or
                not re.fullmatch(r'[a-f0-9]{40}', row['baseline_commit']) or
                row['case_id'] in existing or row['case_id'] in result):
            raise ValueError('extension identity duplicated or invalid; original cases cannot be replaced')
        raw = reader.read(row['input'], raw=True)
        value = json.loads(raw)
        if (not isinstance(value, dict) or value.get('schema_version') != 'cirrodata.localization-input/v1' or
                value.get('case_id') != row['case_id'] or
                not isinstance(value.get('source_policy'), dict) or
                set(value['source_policy']) != {'historical_patch_available', 'labels_available'} or
                any(v is not False for v in value['source_policy'].values())):
            raise ValueError('exact frozen label-free issue input required')
        repo = repositories.get(row['baseline_commit'])
        if (repo is None or git(Path(repo), 'rev-parse', 'HEAD').decode().strip() != row['baseline_commit'] or
                git(Path(repo), 'status', '--porcelain', '--untracked-files=all')):
            raise ValueError('explicit exact clean extension source baseline required')
        result[row['case_id']] = {'case_id': row['case_id'], 'baseline_commit': row['baseline_commit'],
            'input_sha256': digest(raw)}
    reader.verify()
    return result


def extension_rows(cases, state, repositories):
    """Registration cannot synthesize a human decision, label, or coverage."""
    rows = []
    for cid, case in cases.items():
        reviewed = state['case_reviews'].get(cid) if state else None
        if reviewed is not None and any(reviewed[k] != case[k] for k in
                                        ('case_id', 'baseline_commit', 'input_sha256')):
            raise ValueError('extension case review identity drift')
        decision = reviewed['decision'] if reviewed else 'unreviewed'
        supported = reviewed is not None and decision == 'supports_responsibility_draft'
        structured = None
        if supported and cid in state['labels']:
            structured = validate_source_payload(state['labels'][cid], case, repositories)
            structured.pop('approved_payload_sha256')
            structured['label_content_sha256'] = payload_digest(state['labels'][cid])
            structured['approval_provenance'] = 'verified_legacy_and_batch_fact_chain'
        rows.append({'case_id': cid, 'reviewer': reviewed['reviewer'] if reviewed else None,
            'independent_review': reviewed is not None, 'decision': decision,
            'consumption_status': 'structured_label_verified' if structured else
                'structured_label_required' if supported else decision if reviewed else 'extension_review_required',
            'baseline_commit': case['baseline_commit'], 'input_sha256': case['input_sha256'],
            'provisional_primary_domain': None, 'structured_label': structured,
            'citation_paths_are_not_necessary_files': True,
            'unrelated_context_coverage': 'not_evaluated_against_frozen_predictions',
            'unknown_review_delta_items': state['unresolved_by_case'].get(cid, []) if state else [],
            'registration_scope': 'historical_development_not_held_out'})
    return rows


def validate_result_provenance(result, reference, case):
    """Read existing extension result evidence without fabricating a summary."""
    if (not isinstance(result, dict) or reference['outcome'] != 'report_produced' or
            result.get('outcome') != reference['outcome'] or not reference['report'] or not reference['contract'] or
            result.get('control_commit') != reference['control_commit'] or
            result.get('baseline_commit') != case['baseline_commit'] or
            result.get('input_sha256') != case['input_sha256'] or
            result.get('contract_sha256') != reference['contract']['sha256'] or
            result.get('report_sha256') != reference['report']['sha256'] or
            result.get('control_worktree_clean') is not True or
            result.get('counterfactual_replay_generated_today') is not True or
            any(result.get(k) is not False for k in ('labels_consumed', 'runtime_executed', 'held_out_claim'))):
        raise ValueError('exact original historical extension result provenance required')
