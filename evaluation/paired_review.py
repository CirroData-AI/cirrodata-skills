"""Rank-blind two-arm review work; null fields are not approvals."""
from evaluation.investigation_arms import BoundReader, compare_arms
from evaluation.review_consumption import consume_reviews


def prepare_paired_review(root, packet_root, summary_path, summary_sha, baseline_ref, candidate_ref):
    reviews=consume_reviews(packet_root,summary_path,summary_sha)
    cases={row['case_id']:row for row in reviews['cases']}
    reader=BoundReader(root)
    pairs=compare_arms(reader,baseline_ref,candidate_ref,cases)
    rows=[]
    for cid, review in cases.items():
        positive=review['independent_review'] and review['decision']=='supports_responsibility_draft'
        label=None
        coverage=None
        if positive:
            label={key:review[key] for key in ('case_id','baseline_commit','input_sha256')}
            label.update(responsibility_groups=None,relevant_context_paths=None,unrelated_paths=None,
                         source_blobs=None,human_approval=None)
            coverage={key:review[key] for key in ('case_id','baseline_commit','input_sha256')}
            coverage.update(summary_sha256=summary_sha,domain=None,problem_family=None,
                      without_dedicated_path_rule=None,cross_layer=None,assistance=None,
                      basis=None,human_approval=None)
        pair=pairs[cid]
        rows.append({'case_id':cid,'reviewer':review['reviewer'],
            'consumption_status':review['consumption_status'],
            'baseline_outcome':pair['baseline']['outcome'],'candidate_outcome':pair['candidate']['outcome'],
            'comparison_gaps':pair['comparison_gaps'],
            'two_arm_context':pair['unclassified_context'],
            'structured_label_template':label,'coverage_template':coverage})
    reader.verify()
    return {'format':'investigation-paired-review-work/v1','status':'pending_actual_human_review',
            'summary_sha256':summary_sha,'baseline_manifest_sha256':baseline_ref['sha256'],
            'candidate_manifest_sha256':candidate_ref['sha256'],'attempt_denominator':len(rows),
            'classification_order':'path_sorted_union_no_prediction_ranking','cases':rows,
            'quality_metrics_calculated':False,'prediction_input':False,'allowed_files':[],
            'required_tests':[],'automatic_mutation_authorized':False}
