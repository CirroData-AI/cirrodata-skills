"""Evaluator-only paired quality scoring. Missing human truth is never a pass."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from evaluation.investigation_arms import BoundReader, compare_arms
from evaluation import investigation_frozen_cohort as frozen_cohort
from evaluation.review_consumption import consume_reviews, payload_digest, digest
from evaluation.investigation_scoring import validate_protocol, score_separated

from cirrodata_skills import investigation_domain_coverage as domain_coverage
from cirrodata_skills.investigation_domain_coverage import DOMAINS, FORMAL_VERSION, FROZEN_THRESHOLDS_V1


def classify_context(label, pair):
    relevant = set(label['relevant_context_paths'])
    for group in label['responsibility_groups']:
        relevant.update(group['required_files'] + group['required_companions'] + group['read_only_context'])
    unrelated = set(label['unrelated_paths'])
    if relevant & unrelated:
        raise ValueError('contradictory context roles')
    observed = {item['path'] for arm in ('baseline','candidate') for item in pair[arm]['context']}
    for arm in ('baseline','candidate'):
        for item in pair[arm]['context']:
            if item['path'] in label['source_blobs'] and label['source_blobs'][item['path']] != item['blob_id']:
                raise ValueError('prediction context differs from approved exact source blob')
    return observed - relevant - unrelated


def source_scoring_protocol_gaps(label, *arms):
    """V1 ranks source groups, not test/golden evidence or asserted coverage.

    Keep a legitimate human test-role judgment intact, but do not silently drop
    that role or call its impossible source-only match a localization failure.
    A separate, explicitly reviewed protocol is needed to score such labels.
    """
    necessary = {p for group in label['responsibility_groups']
                 for p in group['required_files'] + group['required_companions']}
    non_source = {item['path'] for arm in arms for item in arm['context']
                  if item['kind'] != 'source'}
    unsupported = {p for p in necessary if p in non_source or
                   re.search(r'(^|/)(test|tests|regression-test)(/|$)', p) or
                   p.endswith(('.groovy', '.sql', '.out'))}
    return ['necessary_non_source_role_requires_scoring_protocol_review:' + p for p in sorted(unsupported)]


def score_arm(label, arm, top_k):
    if source_scoring_protocol_gaps(label, arm):
        raise ValueError('necessary non-source role requires explicit scoring protocol review')
    # Report order is frozen evidence ranking. Parent directories are explicitly
    # only ranking proxies; truth is the human-approved complete file alternative.
    ranked_groups = []
    for item in arm['context']:
        parent = item['path'].rpartition('/')[0] or '.'
        if item['kind'] == 'source' and parent not in ranked_groups:
            ranked_groups.append(parent)
    selected = {item['path'] for item in arm['context'] if item['kind']=='source'
                and (item['path'].rpartition('/')[0] or '.') in ranked_groups[:top_k]}
    alternatives = [set(g['required_files'] + g['required_companions']) for g in label['responsibility_groups']]
    complete = any(group <= selected for group in alternatives)
    unrelated = sum(item['path'] in set(label['unrelated_paths']) for item in arm['context'])
    return {'complete_responsibility_hit':complete, 'unrelated_files':unrelated,
            'context_files':len(arm['context']), 'ranked_groups':ranked_groups[:top_k],
            'necessary_path_recall':max(len(group & selected)/len(group) for group in alternatives)}


def validate_coverage(data, summary_sha, reviews):
    if (set(data) != {'format','summary_sha256','cases'}
            or data['format'] != 'investigation-quality-coverage/v1'
            or data['summary_sha256'] != summary_sha or not isinstance(data['cases'],list)
            or len(data['cases']) > len(reviews)):
        raise ValueError('bound coverage contract required')
    result = {}
    for row in data['cases']:
        if set(row) != {'case_id','baseline_commit','input_sha256','summary_sha256',
                        'domain','problem_family','without_dedicated_path_rule',
                        'cross_layer','assistance','basis','human_approval'}:
            raise ValueError('coverage fields invalid')
        cid = row['case_id']
        if cid not in reviews or cid in result:
            raise ValueError('unknown or duplicate coverage case')
        review = reviews[cid]
        if (row['baseline_commit'] != review['baseline_commit'] or row['input_sha256'] != review['input_sha256']
                or row['summary_sha256'] != summary_sha):
            raise ValueError('coverage approval case/input/summary drift')
        approval = row['human_approval']
        if not isinstance(approval,dict):
            raise ValueError('actual coverage approval required, not an empty template')
        payload = {k:v for k,v in row.items() if k!='human_approval'}
        if (not review['independent_review'] or review['decision']!='supports_responsibility_draft'
                or set(approval) != {'reviewer','independence_attested','source','approved_payload_sha256'}
                or approval.get('independence_attested') is not True
                or approval != {'reviewer':review['reviewer'], 'independence_attested':True,
                     'source':'explicit_human_response','approved_payload_sha256':payload_digest(payload)}):
            raise ValueError('exact independent coverage approval required')
        if (row['domain'] not in DOMAINS or row['assistance'] not in ('autonomous','assisted')
                or type(row['without_dedicated_path_rule']) is not bool or type(row['cross_layer']) is not bool
                or not isinstance(row['problem_family'],str) or not 1 <= len(row['problem_family']) <= 128
                or not isinstance(row['basis'],str) or not 1 <= len(row['basis']) <= 2000):
            raise ValueError('explicit bounded coverage classification required')
        result[cid] = row
    return result


def aggregate(rows):
    if not rows:
        return None
    metrics = {}
    for arm in ('baseline','candidate'):
        total = sum(row[arm]['context_files'] for row in rows)
        unrelated = sum(row[arm]['unrelated_files'] for row in rows)
        hits = sum(row[arm]['complete_responsibility_hit'] for row in rows)
        metrics[arm] = {'responsibility_group_recall':hits/len(rows),
                        'responsibility_hits':hits,'case_denominator':len(rows),
                        'unrelated_context_fraction':unrelated/total if total else 0.0,
                        'unrelated_files':unrelated,'context_denominator':total}
        if all('source_responsibility_hit' in row[arm] for row in rows):
            metrics[arm]['source_responsibility_recall'] = sum(
                row[arm]['source_responsibility_hit'] for row in rows) / len(rows)
            metrics[arm]['necessary_test_evidence_recall'] = sum(
                row[arm]['necessary_test_evidence_hit'] for row in rows) / len(rows)
            metrics[arm]['test_evidence_scope'] = 'retrieval_not_assertion_coverage_or_runtime'
    metrics['recall_delta'] = metrics['candidate']['responsibility_group_recall']-metrics['baseline']['responsibility_group_recall']
    metrics['unrelated_context_delta'] = metrics['candidate']['unrelated_context_fraction']-metrics['baseline']['unrelated_context_fraction']
    return metrics


def metric_checks(metrics, gates):
    if metrics is None:
        return {'recall_threshold':False,'recall_non_regression':False,'unrelated_non_regression':False}
    return {'recall_threshold':metrics['candidate']['responsibility_group_recall']>=gates['responsibility_group_recall_min'],
            'recall_non_regression':metrics['recall_delta']>=gates['responsibility_group_recall_vs_same_input_baseline_min_delta'],
            'unrelated_non_regression':metrics['unrelated_context_delta']<=gates['unrelated_context_fraction_vs_same_input_baseline_max_delta']}


def stratified_metrics(eligible, incomplete, original_ids):
    """No pooling of original/extension controls or assisted/autonomous arms."""
    result={}
    for cohort in ('original','extension'):
        missing=any((cid in original_ids)==(cohort=='original') for cid in incomplete)
        for assistance in ('autonomous','assisted'):
            result[(cohort,assistance)]=None if missing else aggregate(
                [row for row in eligible if row['cohort']==cohort and row['assistance']==assistance])
    return result


def evaluate(root, packet_root, summary_path, summary_sha, baseline_ref, candidate_ref,
             thresholds_ref, input_lock_ref, *, structured_path=None, structured_sha=None,
             coverage_ref=None, repositories=None, review_batch_ref=None, review_receipt_ref=None,
             scoring_protocol_ref=None, extension_inventory_ref=None, product_version=None,
             coverage_policy_ref=None, historical_proof_ref=None):
    """Validate raw arms and actual receipts before calculating any correctness."""
    formal = product_version == FORMAL_VERSION
    if any(formal != (ref is not None) for ref in (coverage_policy_ref, historical_proof_ref)):
        raise ValueError('formal 0.18.0 requires its coverage policy and historic cohort proof')
    if formal and (scoring_protocol_ref is None
                   or scoring_protocol_ref.get('sha256') != domain_coverage.FROZEN_SCORING_PROTOCOL_V2):
        raise ValueError('formal 0.18.0 requires the exact separated scoring protocol')
    reader = BoundReader(root, strict_json=formal)
    modules = (Path(__file__), Path(__file__).with_name('investigation_arms.py'),
               Path(__file__).with_name('review_consumption.py'),
               Path(__file__).with_name('review_batches.py'),
               Path(__file__).with_name('investigation_scoring.py'),
               Path(__file__).with_name('investigation_extensions.py'))
    if formal:
        modules += (Path(domain_coverage.__file__), Path(frozen_cohort.__file__))
        policy = reader.read(coverage_policy_ref)
        domain_coverage.verify_policy(policy, coverage_policy_ref['sha256'], product_version)
        frozen = frozen_cohort.read_frozen_cohort(reader, historical_proof_ref)
        if baseline_ref['sha256'] != frozen['baseline_sha256']:
            raise ValueError('formal scoring requires the frozen historical baseline attempts')
    implementation = {p.name:digest(p.read_bytes()) for p in modules}
    thresholds = reader.read(thresholds_ref)
    lock = reader.read(input_lock_ref)
    protocol = validate_protocol(reader, scoring_protocol_ref) if scoring_protocol_ref else None
    if (thresholds_ref['sha256'] != FROZEN_THRESHOLDS_V1
            or thresholds.get('format') != 'investigation-evaluation-thresholds/v1'
            or input_lock_ref['sha256'] != thresholds['baseline_input_lock_sha256']
            or lock['control_commit'] != thresholds['baseline_control_commit']):
        raise ValueError('original frozen threshold/input lock binding required')
    reviews = consume_reviews(packet_root, summary_path, summary_sha,
                structured_path=structured_path, structured_sha256=structured_sha, repositories=repositories,
                review_batch_ref=review_batch_ref, review_receipt_ref=review_receipt_ref,
                extension_inventory_ref=extension_inventory_ref, strict_json=formal)
    if formal:
        frozen_cohort.verify_frozen_reviews(frozen, summary_sha, {
            'structured_labels': structured_sha,
            'coverage': coverage_ref['sha256'] if coverage_ref else None,
            'review_batch': review_batch_ref['sha256'] if review_batch_ref else None,
            'review_receipt': review_receipt_ref['sha256'] if review_receipt_ref else None,
            'extension_inventory': extension_inventory_ref['sha256'] if extension_inventory_ref else None,
        }, reviews['cases'])
    by_id = {row['case_id']:row for row in reviews['cases']}
    original_ids = {row['case_id'] for row in lock['cases']}
    if formal and (len(by_id) != len(reviews['cases']) or len(original_ids) != len(lock['cases'])):
        raise ValueError('duplicate case identity in formal quality evidence')
    if not original_ids <= set(by_id):
        raise ValueError('original attempts must remain in comparison')
    for row in lock['cases']:
        if (by_id[row['case_id']]['input_sha256'] != row['sha256']
                or by_id[row['case_id']]['baseline_commit'] != row['baseline_commit']):
            raise ValueError('review packet differs from original frozen input lock')
    pairs = compare_arms(reader, baseline_ref, candidate_ref, by_id, include_test_evidence=protocol is not None)
    if formal and len({pair['candidate']['control_commit'] for pair in pairs.values()}) != 1:
        raise ValueError('formal quality cannot mix candidate commits')
    coverage = validate_coverage(reader.read(coverage_ref),summary_sha,by_id) if coverage_ref else {}
    for cid, row in reviews.get('delta_review', {}).get('coverage', {}).items():
        if (cid not in by_id or not by_id[cid]['independent_review'] or
                by_id[cid]['decision'] != 'supports_responsibility_draft' or
                any(row[k] != by_id[cid][k] for k in ('case_id', 'baseline_commit', 'input_sha256'))):
            raise ValueError('delta coverage requires independent case admission and exact identity')
        coverage[cid] = row
    gates, prerequisites = thresholds['gates'], thresholds['prerequisites']
    if gates['top_k'] != 5:
        raise ValueError('this scoring protocol requires frozen top-5')
    rows, eligible, incomplete = [], [], []
    for cid, review in by_id.items():
        pair = pairs[cid]
        if cid in original_ids and pair['baseline']['control_commit'] != thresholds['baseline_control_commit']:
            raise ValueError('original baseline cannot be replaced with a later prediction')
        label = review['structured_label']
        gaps = list(pair['comparison_gaps'])
        if review.get('unknown_review_delta_items'):
            gaps.append('new_or_disputed_judgments_unknown')
        positive = review['independent_review'] and review['decision']=='supports_responsibility_draft'
        if positive:
            if label is None:
                gaps.append('structured_label_required')
            if cid not in coverage:
                gaps.append('approved_coverage_required')
        elif review['decision']=='baseline_not_applicable' and review['independent_review']:
            gaps.append('baseline_not_applicable_retained')
        else:
            gaps.append(review['consumption_status'])
        if label is not None:
            if protocol is None:
                gaps.extend(source_scoring_protocol_gaps(label, pair['baseline'], pair['candidate']))
            unknown = sorted(classify_context(label,pair))
            if unknown:
                gaps.append('two_arm_context_classification_incomplete')
        else:
            unknown = [r['path'] for r in pair['unclassified_context']]
        row = {'case_id':cid,'cohort':'original' if cid in original_ids else 'extension',
               'baseline_outcome':pair['baseline']['outcome'],'candidate_outcome':pair['candidate']['outcome'],
               'gaps':gaps,'unclassified_context_paths':unknown,'baseline':None,'candidate':None,
               'assistance':coverage[cid]['assistance'] if cid in coverage else 'unconfirmed'}
        if positive and not gaps:
            for arm in ('baseline','candidate'):
                scorer = score_separated if protocol else score_arm
                row[arm] = scorer(label,pair[arm],gates['top_k'])
            eligible.append(row)
        elif positive:
            incomplete.append(cid)
        rows.append(row)
    autonomous = [r for r in eligible if r['assistance']=='autonomous']
    assisted = [r for r in eligible if r['assistance']=='assisted']
    # Never cherry-pick away an independently supported but incompletely labeled case.
    strata = stratified_metrics(eligible,incomplete,original_ids)
    metrics = strata[('original','autonomous')]
    extension_metrics = strata[('extension','autonomous')]
    disclosure = {}
    if formal:
        domains, disclosure, enough_cases, enough_domains = domain_coverage.formal_domain_coverage(
            autonomous, coverage, by_id, policy)
        disclosure['original_input_lock_sha256'] = input_lock_ref['sha256']
        disclosure['historical_proof_sha256'] = historical_proof_ref['sha256']
    else:
        domains = {domain:sum(coverage[r['case_id']]['domain']==domain for r in autonomous) for domain in DOMAINS}
        enough_cases = len(autonomous) >= prerequisites['reviewed_real_cases_min']
        enough_domains = (sum(n >= prerequisites['cases_per_group_min'] for n in domains.values())
                          >= prerequisites['domain_groups_min'])
    families = {coverage[r['case_id']]['problem_family'] for r in autonomous
                if coverage[r['case_id']]['without_dedicated_path_rule']}
    useful_families = {coverage[r['case_id']]['problem_family'] for r in autonomous
                      if coverage[r['case_id']]['without_dedicated_path_rule'] and r['candidate']['complete_responsibility_hit']}
    cross_layer = {coverage[r['case_id']]['problem_family'] for r in autonomous if coverage[r['case_id']]['cross_layer']}
    checks = {'reviewed_real_cases':enough_cases,
              'six_domain_coverage':enough_domains,
              'rule_uncovered_families':len(families)>=prerequisites['without_dedicated_path_rule_families_min'],
              'cross_layer_families':len(cross_layer)>=prerequisites['cross_layer_families_min'],
              'all_supported_cases_consumed':not incomplete,
              'reviewed_useful_uncovered_families':len(useful_families)>=gates['rule_uncovered_families_with_reviewed_useful_clues_min']}
    checks.update(metric_checks(metrics,gates))
    blocked = incomplete or metrics is None or not all(checks[k] for k in (
        'reviewed_real_cases','six_domain_coverage','rule_uncovered_families','cross_layer_families','all_supported_cases_consumed'))
    reader.verify()
    # Re-read human/source bindings too, not just the prediction files.
    if reviews != consume_reviews(packet_root,summary_path,summary_sha,structured_path=structured_path,
                                 structured_sha256=structured_sha,repositories=repositories,
                                 review_batch_ref=review_batch_ref,review_receipt_ref=review_receipt_ref,
                                 extension_inventory_ref=extension_inventory_ref, strict_json=formal):
        raise ValueError('human labels changed during scoring')
    if implementation != {p.name:digest(p.read_bytes()) for p in modules}:
        raise ValueError('scoring implementation changed during consumption')
    return {'format':'investigation-paired-quality/v2' if protocol else 'investigation-paired-quality/v1',
            'status':'blocked' if blocked else 'passed' if all(checks.values()) else 'failed',
            'scoring_protocol':protocol if protocol else 'complete_alternative_with_companions_in_top5_parent_proxies/v1',
            'scoring_protocol_sha256': scoring_protocol_ref['sha256'] if protocol else None,
            'extension_inventory': reviews.get('extension_inventory'),
            'summary_sha256':summary_sha,'baseline_manifest_sha256':baseline_ref['sha256'],
            'scoring_implementation_sha256':implementation,
            'candidate_manifest_sha256':candidate_ref['sha256'],'thresholds_sha256':thresholds_ref['sha256'],
            'attempt_denominator':len(rows),'independent_responses':reviews['independent_responses'],
            'independent_supports':reviews['independent_supports'],'structured_labels_verified':reviews['structured_labels_verified'],
            'scored_autonomous_cases':len(autonomous),'scored_assisted_cases':len(assisted),
            'unscored_supported_cases':incomplete,'cases':rows,'original_metrics':metrics,
            'extension_metrics':extension_metrics,'assisted_metrics':{
                cohort:strata[(cohort,'assisted')] for cohort in ('original','extension')},
            **disclosure, 'domain_counts':domains,'checks':checks,'quality_metrics_calculated':metrics is not None,
            'quality_scope':'independent_autonomous_labels_only_original_and_extension_separate',
            'engineering_gates':'separate_bound_recovery_non_regression_evidence_required',
            'release_ready':False,'held_out_claim':False,'prediction_input':False,
            'allowed_files':[],'required_tests':[],'automatic_mutation_authorized':False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root','packet-root','summary','baseline','candidate','thresholds','input-lock'):
        parser.add_argument('--'+name,required=True,type=Path)
    for name in ('summary','baseline','candidate','thresholds','input-lock'):
        parser.add_argument('--'+name+'-sha256',required=True)
    parser.add_argument('--structured-labels',type=Path)
    parser.add_argument('--structured-sha256')
    parser.add_argument('--coverage',type=Path)
    parser.add_argument('--coverage-sha256')
    parser.add_argument('--repo',action='append',default=[])
    parser.add_argument('--review-batch', help='packet-relative path=SHA256')
    parser.add_argument('--review-receipt', help='packet-relative path=SHA256')
    parser.add_argument('--scoring-protocol', type=Path)
    parser.add_argument('--scoring-protocol-sha256')
    parser.add_argument('--extension-inventory', help='packet-relative path=SHA256')
    parser.add_argument('--product-version', help='Exact product version for a versioned policy')
    parser.add_argument('--coverage-policy', type=Path)
    parser.add_argument('--coverage-policy-sha256')
    parser.add_argument('--historical-proof', type=Path)
    parser.add_argument('--historical-proof-sha256')
    args=parser.parse_args()
    def ref(name):
        return {'path':str(getattr(args,name).resolve().relative_to(args.root.resolve())),
                'sha256':getattr(args,name+'_sha256')}
    if (args.coverage is None)!=(args.coverage_sha256 is None):
        parser.error('coverage requires path and hash together')
    if (args.scoring_protocol is None)!=(args.scoring_protocol_sha256 is None):
        parser.error('scoring protocol requires path and hash together')
    for name in ('coverage_policy', 'historical_proof'):
        if (getattr(args, name) is None) != (getattr(args, name+'_sha256') is None):
            parser.error(name.replace('_', ' ')+' requires path and hash together')
    repositories={}
    for value in args.repo:
        commit,path=value.split('=',1)
        if commit in repositories:parser.error('duplicate source baseline')
        repositories[commit]=Path(path)
    def review_ref(value):
        path, sha = value.rsplit('=', 1)
        return {'path': path, 'sha256': sha}
    print(json.dumps(evaluate(args.root,args.packet_root,args.summary,args.summary_sha256,
        ref('baseline'),ref('candidate'),ref('thresholds'),ref('input_lock'),
        structured_path=args.structured_labels,structured_sha=args.structured_sha256,
        coverage_ref=ref('coverage') if args.coverage else None,repositories=repositories,
        review_batch_ref=review_ref(args.review_batch) if args.review_batch else None,
        review_receipt_ref=review_ref(args.review_receipt) if args.review_receipt else None,
        scoring_protocol_ref=ref('scoring_protocol') if args.scoring_protocol else None,
        extension_inventory_ref=review_ref(args.extension_inventory) if args.extension_inventory else None,
        product_version=args.product_version, coverage_policy_ref=ref('coverage_policy') if args.coverage_policy else None,
        historical_proof_ref=ref('historical_proof') if args.historical_proof else None),
        indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
