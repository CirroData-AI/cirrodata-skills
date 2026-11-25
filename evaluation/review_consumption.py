"""Evaluator-only human review consumption; never a prediction or edit input."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

from cirrodata_skills.investigation_domain_coverage import unique_json
from evaluation.investigation_readiness import git


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def payload_digest(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def paths(value):
    if (not isinstance(value, list) or len(value) > 128
            or any(not isinstance(item, str) for item in value) or len(set(value)) != len(value)):
        raise ValueError('bounded unique path list required')
    for item in value:
        path = PurePosixPath(item)
        if (not item or path.is_absolute() or '..' in path.parts
                or '\\' in item or str(path) != item or item == '.'):
            raise ValueError('unsafe label path')
    return set(value)


def validate_structured_label(label, case, reviewer, repositories):
    """A source citation alone cannot supply a necessary-file or unrelated label."""
    required = {'case_id', 'baseline_commit', 'input_sha256', 'responsibility_groups',
                'relevant_context_paths', 'unrelated_paths', 'source_blobs', 'human_approval'}
    if set(label) != required:
        raise ValueError('structured label fields invalid')
    for key in ('case_id', 'baseline_commit', 'input_sha256'):
        if label[key] != case[key]:
            raise ValueError('structured label input/baseline drift')
    approval = label['human_approval']
    payload = {k: v for k, v in label.items() if k != 'human_approval'}
    if (set(approval) != {'reviewer', 'independence_attested', 'source', 'approved_payload_sha256'}
            or approval.get('reviewer') != reviewer or approval.get('independence_attested') is not True
            or approval.get('source') != 'explicit_human_response'
            or approval.get('approved_payload_sha256') != payload_digest(payload)):
        raise ValueError('exact structured label approval required')
    return validate_source_payload(payload, case, repositories)


def validate_source_payload(payload, case, repositories):
    """Validate source facts without inventing an approval for their container."""
    required = {'case_id', 'baseline_commit', 'input_sha256', 'responsibility_groups',
                'relevant_context_paths', 'unrelated_paths', 'source_blobs'}
    if set(payload) != required or any(payload[k] != case[k] for k in
                                       ('case_id', 'baseline_commit', 'input_sha256')):
        raise ValueError('source payload identity/fields invalid')
    label = payload
    groups = label['responsibility_groups']
    if not isinstance(groups, list) or not 1 <= len(groups) <= 8:
        raise ValueError('bounded responsibility alternatives required')
    necessary, context, seen = set(), paths(label['relevant_context_paths']), set()
    for group in groups:
        if set(group) != {'required_files', 'required_companions', 'read_only_context'}:
            raise ValueError('responsibility group fields invalid')
        files, companions, read_only = (paths(group[k]) for k in
                                        ('required_files', 'required_companions', 'read_only_context'))
        if not files or files & companions or (files | companions) & read_only:
            raise ValueError('necessary and read-only roles conflict')
        key = payload_digest({k: sorted(v) for k, v in
                              [('files', files), ('companions', companions), ('read_only', read_only)]})
        if key in seen:
            raise ValueError('duplicate responsibility alternative')
        seen.add(key)
        necessary |= files | companions
        context |= read_only
    unrelated = paths(label['unrelated_paths'])
    if unrelated & (necessary | context):
        raise ValueError('unrelated label contradicts responsibility/context')
    all_paths = necessary | context | unrelated
    if len(all_paths) > 128 or set(label['source_blobs']) != all_paths:
        raise ValueError('all label paths require bounded exact blob bindings')
    repo = repositories.get(case['baseline_commit'])
    if repo is None or git(repo, 'rev-parse', 'HEAD').decode().strip() != case['baseline_commit']:
        raise ValueError('explicit exact-baseline source required')
    if git(repo, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('label source worktree is not clean')
    for path in sorted(all_paths):
        raw = git(repo, 'ls-tree', '-z', case['baseline_commit'], '--', path).split(b'\0')[0]
        metadata, separator, name = raw.partition(b'\t')
        fields = metadata.split()
        if (not separator or name.decode() != path or fields[0] not in (b'100644', b'100755')
                or fields[2].decode() != label['source_blobs'][path]):
            raise ValueError('label path/blob missing or drifted')
    return {'responsibility_groups': groups, 'source_blobs':label['source_blobs'],
            'relevant_context_paths': label['relevant_context_paths'],
            'unrelated_paths': label['unrelated_paths'], 'approved_payload_sha256': payload_digest(payload)}


def consume_reviews(packet_root, summary_path, summary_sha256, *, structured_path=None,
                    structured_sha256=None, repositories=None, review_batch_ref=None,
                    review_receipt_ref=None, extension_inventory_ref=None, strict_json=False):
    root = Path(packet_root).resolve()
    bindings = {}
    decode = unique_json if strict_json else json.loads

    def read(path, expected=None):
        path = Path(path).absolute()
        if path.is_symlink() or not path.resolve().is_relative_to(root) or path.stat().st_size > 4194304:
            raise ValueError('review binding must remain inside the evaluator packet root')
        raw = path.read_bytes()
        sha = digest(raw)
        if expected is not None and sha != expected:
            raise ValueError('review binding hash drift')
        if path in bindings and bindings[path] != sha:
            raise ValueError('review binding changed between reads')
        bindings[path] = sha
        return decode(raw)

    summary = read(summary_path, summary_sha256)
    if summary.get('record_type') != 'responsibility_review_submission_effective_summary':
        raise ValueError('effective review summary required')
    if summary.get('approval_authorizes_editing') is not False or summary.get('approval_authorizes_release') is not False:
        raise ValueError('review summary cannot authorize execution or release')
    packet = read(root / 'review-packet.json', summary['packet_sha256'])
    # The original form is source provenance, not a source of effective approvals.
    source = root / summary['source_submission']
    if source.is_symlink() or not source.resolve().is_relative_to(root) or digest(source.read_bytes()) != summary['source_submission_sha256']:
        raise ValueError('review submission drift')
    bindings[source] = summary['source_submission_sha256']
    prior = read(root / summary['supersedes_summary'], summary['supersedes_summary_sha256'])
    cases = {c['case_id']: c for c in packet['cases']}
    if strict_json and len(cases) != len(packet['cases']):
        raise ValueError('duplicate case identity in formal review packet')
    refs = summary.get('independence_attestations')
    if refs is None:
        refs = [{'path': summary['independence_attestation_record'],
                 'sha256': summary['independence_attestation_sha256']}]
    if not isinstance(refs, list) or not 1 <= len(refs) <= 32:
        raise ValueError('bounded independent confirmation list required')
    attested = {}
    for ref in refs:
        attestation = read(root / ref['path'], ref['sha256'])
        read(root / attestation['prior_summary'], attestation['prior_summary_sha256'])
        ids = attestation['affected_case_ids']
        if (not ids or len(ids) != len(set(ids)) or not set(ids) <= set(cases)
                or set(ids) & set(attested) or not attestation.get('reviewer')
                or attestation.get('independence_attested') is not True
                or any(attestation.get(k) is not False for k in ('participated_in_localization',
                           'participated_in_rule_changes', 'prediction_rankings_viewed_before_conclusion'))
                or attestation['packet_sha256'] != summary['packet_sha256']):
            raise ValueError('independence confirmation binding invalid')
        attested.update({cid: attestation['reviewer'] for cid in ids})
    identities = {}
    identity_refs = summary.get('reviewer_corrections')
    if identity_refs is None:
        identity_refs = ([{'path': summary['attribution_correction_record'],
                           'sha256': summary['attribution_correction_sha256']}]
                         if 'attribution_correction_record' in summary else [])
    if not isinstance(identity_refs, list) or len(identity_refs) > 32:
        raise ValueError('bounded reviewer correction list required')
    for ref in identity_refs:
        identity = read(root / ref['path'], ref['sha256'])
        read(root / identity['prior_summary'], identity['prior_summary_sha256'])
        for cid in identity['affected_case_ids']:
            if cid not in cases or cid in identities:
                raise ValueError('duplicate or unknown reviewer correction')
            identities[cid] = identity['corrected_reviewer']
    records = summary['records']
    if len(records) != len(cases) or {r['case_id'] for r in records} != set(cases):
        raise ValueError('review inventory duplicate or incomplete')
    old = {r['case_id']: r for r in prior['records']}
    labels = {}
    if (structured_path is None) != (structured_sha256 is None):
        raise ValueError('structured labels require explicit path and hash together')
    if structured_path is not None:
        data = read(structured_path, structured_sha256)
        if (set(data) != {'format', 'summary_sha256', 'cases'}
                or data.get('format') != 'investigation-structured-labels/v1'
                or data.get('summary_sha256') != summary_sha256):
            raise ValueError('structured labels summary binding invalid')
        if len(data['cases']) > len(cases):
            raise ValueError('structured label inventory exceeds review inventory')
        for label in data['cases']:
            cid = label['case_id']
            if cid not in cases or cid in labels:
                raise ValueError('unknown or duplicate structured label')
            labels[cid] = label
    batch_state = None
    if review_receipt_ref is not None and review_batch_ref is None:
        raise ValueError('delta receipt requires a frozen review batch')
    if review_batch_ref is not None:
        from evaluation.investigation_arms import BoundReader
        from evaluation.review_batches import consume_batch
        batch_reader = BoundReader(root, strict_json=strict_json)
        batch_state = consume_batch(batch_reader, review_batch_ref, repositories or {}, review_receipt_ref)
    extensions = {}
    if extension_inventory_ref is not None:
        from evaluation.investigation_extensions import load_extensions, extension_rows
        from evaluation.investigation_arms import BoundReader
        extension_reader = BoundReader(root, strict_json=strict_json)
        extensions = load_extensions(extension_reader, extension_inventory_ref, cases, repositories or {})
        cases.update(extensions)
    rows = []
    for row in records:
        cid = row['case_id']
        original = read(root / row['record'], row['sha256'])
        if any(original[k] != row[k] for k in ('case_id', 'decision')):
            raise ValueError('effective review changed the original case decision')
        if original.get('packet_sha256') != summary['packet_sha256']:
            raise ValueError('case review packet binding drift')
        if row['record'] != old[cid]['record'] or row['sha256'] != old[cid]['sha256']:
            if (original.get('supersedes_review_record') != old[cid]['record']
                    or original.get('supersedes_review_sha256') != old[cid]['sha256']):
                raise ValueError('new case review requires an explicit append-only predecessor')
            read(root / old[cid]['record'], old[cid]['sha256'])
        independent = cid in attested
        reviewer = attested[cid] if independent else original['reviewer']
        if reviewer != original['reviewer'] and identities.get(cid) != reviewer:
            raise ValueError('reviewer override lacks exact identity correction')
        if row['independent_review'] is not independent or row['reviewer'] != reviewer:
            raise ValueError('effective reviewer or independence drift')
        if row['decision'] not in ('supports_responsibility_draft', 'baseline_not_applicable',
                                   'rejects_responsibility_draft', 'evidence_insufficient'):
            raise ValueError('unsupported review decision')
        decision = row['decision']
        prior_review = None
        delta_case_review = batch_state['case_reviews'].get(cid) if batch_state is not None else None
        if delta_case_review is not None:
            if any(delta_case_review[k] != cases[cid][k] for k in ('case_id', 'baseline_commit', 'input_sha256')):
                raise ValueError('batch case decision identity drift')
            if (decision, independent, reviewer) != (delta_case_review['decision'], True, delta_case_review['reviewer']):
                prior_review = {'decision': decision, 'independent_review': independent, 'reviewer': reviewer,
                                'record': row['record'], 'sha256': row['sha256']}
            decision, independent, reviewer = delta_case_review['decision'], True, delta_case_review['reviewer']
        supported = independent and decision == 'supports_responsibility_draft'
        structured = None
        if cid in labels:
            if not supported and delta_case_review is None:
                raise ValueError('structured positive label requires independently supported responsibility')
            if supported:
                # Legacy approval keeps its original signer even if a newer
                # independently approved case decision has a different author.
                signer = labels[cid]['human_approval']['reviewer'] if delta_case_review else reviewer
                structured = validate_structured_label(labels[cid], cases[cid], signer, repositories or {})
        if batch_state is not None and cid in batch_state['labels']:
            if not supported and delta_case_review is None:
                # A source-label delta cannot invent a case's independent
                # admission/decision or override a participant response.
                raise ValueError('batch source facts require independently supported case admission')
            if supported:
                payload = batch_state['labels'][cid]
                structured = validate_source_payload(payload, cases[cid], repositories or {})
                structured.pop('approved_payload_sha256')
                structured['label_content_sha256'] = payload_digest(payload)
                structured['approval_provenance'] = 'verified_legacy_and_batch_fact_chain'
        status = ('participant_response' if not independent else 'structured_label_verified'
                  if structured else 'structured_label_required' if supported else decision)
        rows.append({'case_id': cid, 'reviewer': reviewer, 'independent_review': independent,
                     'decision': decision, 'consumption_status': status,
                     'baseline_commit': cases[cid]['baseline_commit'], 'input_sha256': cases[cid]['input_sha256'],
                     'provisional_primary_domain': cases[cid]['provisional_primary_domain'],
                     'structured_label': structured,
                     'citation_paths_are_not_necessary_files': True,
                     'unrelated_context_coverage': 'not_evaluated_against_frozen_predictions'})
        if batch_state is not None:
            rows[-1]['unknown_review_delta_items'] = batch_state['unresolved_by_case'].get(cid, [])
            if prior_review is not None:
                rows[-1]['prior_review_preserved'] = prior_review
    if extensions:
        rows.extend(extension_rows(extensions, batch_state, repositories or {}))
    for path, sha in bindings.items():
        if path.is_symlink() or digest(path.read_bytes()) != sha:
            raise ValueError('review inputs changed during consumption')
    if batch_state is not None:
        batch_reader.verify()
    if extension_inventory_ref is not None:
        extension_reader.verify()
    result = {'format': 'investigation-review-consumption/v1', 'summary_sha256': summary_sha256,
            'cases': rows, 'independent_responses': sum(r['independent_review'] for r in rows),
            'independent_supports': sum(r['independent_review'] and r['decision'] == 'supports_responsibility_draft' for r in rows),
            'structured_labels_verified': sum(r['structured_label'] is not None for r in rows),
            'status': 'label_consumption_only_not_quality_acceptance',
            'responsibility_recall': None, 'unrelated_context_fraction': None,
            'quality_metrics_calculated': False, 'prediction_input': False,
            'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False}
    if batch_state is not None:
        result['delta_review'] = {key: batch_state[key] for key in (
            'batch_sha256', 'approved_items', 'unknown_items', 'rejected_items',
            'prior_approvals_preserved', 'coverage')}
        result['delta_review'].update(batch=review_batch_ref, receipt=review_receipt_ref,
            unadmitted_case_ids=sorted((set(batch_state['labels']) | set(batch_state['case_reviews'])) - set(cases)))
    if extension_inventory_ref is not None:
        result['extension_inventory'] = {'reference': extension_inventory_ref,
            'registered_case_ids': sorted(extensions), 'registration_is_not_approval': True,
            'original_case_denominator': len(records)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet-root', type=Path, required=True)
    parser.add_argument('--summary', type=Path, required=True)
    parser.add_argument('--summary-sha256', required=True)
    parser.add_argument('--structured-labels', type=Path)
    parser.add_argument('--structured-sha256')
    parser.add_argument('--repo', action='append', default=[], help='exact commit=explicit clean source checkout')
    parser.add_argument('--review-batch', help='packet-relative path=SHA256')
    parser.add_argument('--review-receipt', help='packet-relative path=SHA256; omit for unknown')
    parser.add_argument('--extension-inventory', help='packet-relative path=SHA256; registration is not approval')
    args = parser.parse_args()
    repositories = {}
    for item in args.repo:
        commit, path = item.split('=', 1)
        if commit in repositories:
            raise ValueError('duplicate baseline mapping')
        repositories[commit] = Path(path)
    def reference(value):
        path, sha = value.rsplit('=', 1)
        return {'path': path, 'sha256': sha}
    print(json.dumps(consume_reviews(args.packet_root, args.summary, args.summary_sha256,
          structured_path=args.structured_labels, structured_sha256=args.structured_sha256,
          repositories=repositories,
          review_batch_ref=reference(args.review_batch) if args.review_batch else None,
          review_receipt_ref=reference(args.review_receipt) if args.review_receipt else None,
          extension_inventory_ref=reference(args.extension_inventory) if args.extension_inventory else None), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
