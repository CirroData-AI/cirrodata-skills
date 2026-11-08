"""Consume limiting reviewer evidence without promoting suggestions to positive labels."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.operators.prepare_v018_remaining_domains import QUESTIONS
from evaluation.review_consumption import payload_digest


ROOT = Path(__file__).resolve().parents[2]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
SOURCE_PACKET = PACKET / 'review-requests/2026-11-07-remaining-domains-source-v3'
KINDS = {
    'issue-60213-cloud-restore-state': 'static_callback_hypothesis_requires_visible_state_evidence',
    'issue-64828-integer-division-boundary': 'responsibility_hint_supported_failure_path_not_proven',
    'development-68716-41-v1': 'normative_semantics_missing_conditional_groups_not_selected',
    'community-68722-v1': 'normative_numeric_semantics_and_modification_side_unresolved',
    'community-69062-v1': 'external_dependency_source_and_reproduction_missing',
    'community-66024-v1': 'existing_role_approval_preserved_coverage_not_scorable',
}
NEXT = {
    'issue-60213-cloud-restore-state': ['verify_actual_polymorphic_deserialization_callback',
        'compare_before_after_restart_metadata_and_visible_replica_allocation', 'separate_cloud_distribution_design_from_restart_symptom'],
    'issue-64828-integer-division-boundary': ['bind_vendored_dependency_revision_and_patch',
        'verify_constant_vs_vector_dispatch_and_nullable_adaptation', 'do_not_infer_hardware_trap_from_scalar_expression_only'],
    'development-68716-41-v1': ['establish_normative_overlap_and_negative_count_semantics',
        'retain_fe_and_be_conditional_explanations_without_selecting_for_recall'],
    'community-68722-v1': ['establish_normative_binary_vs_decimal_conversion_semantics',
        'reread_largeint_branch_in_exact_source_before_approving_a_modification_side'],
    'community-69062-v1': ['expose_gitlink_boundary_and_exact_dependency_commit',
        'obtain_exact_dependency_source_before_assigning_truncation_ownership', 'retain_explicit_length_counterevidence'],
    'community-66024-v1': ['retain_unavailable_original_contract',
        'do_not_replace_unknown_assistance_with_autonomous', 'freeze_distinct_comparable_auth_assets'],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse(text, pending):
    expected = {row['case_id']: row for row in pending['cases']}
    if set(expected) != set(KINDS):
        raise ValueError('exact six-case evidence-sufficiency worklist required')
    rows = []
    seen = set()
    for section in re.split(r'^## ', text, flags=re.M)[1:]:
        cid = section.splitlines()[0].strip()
        if cid not in expected or cid in seen:
            raise ValueError('unknown or duplicate reviewer section')
        seen.add(cid)
        personal = re.findall(r'^- 本人姓名：(.*)$', section, re.M)
        participation = re.findall(r'^- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：(.*)$', section, re.M)
        if len(personal) != 1 or personal[0].strip() != 'gaotianpeng' or len(participation) != 1:
            raise ValueError('personal source and literal participation response required')
        source = expected[cid]
        hashes = set(re.findall(r'\b[a-f0-9]{64}\b', section))
        coverage = source['coverage_proposal']
        if (payload_digest(coverage['payload']) != coverage['payload_sha256']
                or coverage['payload_sha256'] not in hashes):
            raise ValueError('coverage proposal hash differs from reviewer response')
        proposal = source['source_role_proposal']
        if proposal is not None and (payload_digest(proposal['payload']) != proposal['payload_sha256']
                                     or proposal['payload_sha256'] not in hashes):
            raise ValueError('source proposal hash differs from reviewer response')
        if '证据不足' not in section:
            raise ValueError('this intake accepts limiting evidence only, not inferred positive approvals')
        rows.append({'case_id': cid, 'reviewer': personal[0].strip(),
            'literal_participation_response': participation[0].strip(),
            'new_independence_attestation_created': False,
            'statement_kind': KINDS[cid], 'limiting_statement_original': section,
            'source_proposal_sha256': proposal['payload_sha256'] if proposal else None,
            'coverage_proposal_sha256': coverage['payload_sha256'],
            'source_responsibility_partial_support_is_not_root_cause_confirmation': True,
            'existing_source_approval_preserved': source['existing_source_approval_preserved'],
            'human_approval': None, 'root_cause_verified': False,
            'quality_promotion_allowed': False, 'next_evidence_actions': NEXT[cid]})
    if seen != set(expected):
        raise ValueError('incomplete six-case response')
    return rows


def consume(response, response_sha, output):
    if sha(response) != response_sha:
        raise ValueError('explicit filled response hash drift')
    if sha(SOURCE_PACKET / 'inventory.json') != '25c4682b3fd6c7ecb74cf8094b1442b6afaef27f7911118d30ce071d889f222b':
        raise ValueError('reviewed source packet binding drift')
    pending = json.loads((SOURCE_PACKET / 'pending.json').read_bytes())
    rows = parse(response.read_text(), pending)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(response, output / 'response.original.md')
    def write(name, data):
        with (output / name).open('x') as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    write('consumption.json', {'format': 'review-evidence-sufficiency-consumption/v1',
        'recorded_on': '2026-11-08', 'status': 'limiting_evidence_consumed_not_positive_approval',
        'source_response_sha256': response_sha, 'source_inventory_sha256': sha(SOURCE_PACKET / 'inventory.json'),
        'operator_sha256': sha(Path(__file__)), 'cases': rows,
        'new_positive_structured_labels': 0, 'new_coverage_approvals': 0,
        'prior_positive_approvals_not_overwritten': True,
        'formal_review_summary_not_rewritten_from_advisory_wording': True,
        'quality_metrics_calculated': False, 'runtime_executed': False,
        'prediction_input': False, 'release_ready': False,
        'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write('inventory.json', {'files': [{'path': p.name, 'sha256': sha(p), 'size_bytes': p.stat().st_size}
        for p in sorted(output.iterdir()) if p.is_file()]})
    return {'responses_consumed': len(rows), 'new_positive_labels': 0,
            'inventory_sha256': sha(output / 'inventory.json')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--response', type=Path, required=True)
    parser.add_argument('--response-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(consume(args.response, args.response_sha256, args.output)))
