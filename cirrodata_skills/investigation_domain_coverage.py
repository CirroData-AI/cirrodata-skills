"""Approved six-domain policy for the exact formal 0.18.0 release."""

import json

DOMAINS = ('FE analysis/rewrite', 'BE scalar/execution', 'LOAD/protocol',
           'storage/recovery', 'catalog/schema-change', 'auth/transaction')
FORMAL_VERSION = '0.18.0'
POLICY_FORMAT = 'investigation-domain-coverage/0.18.0-v1'
POLICY_SHA256 = '2b1b258c069cdbaf954ed7fdf57c3ade6316f568a3641f3a3eda7fd3664e31f0'
FROZEN_THRESHOLDS_V1 = '12752260572ee8ae0d9cbaba0420d692e078ab6451e358f66c3284695e0d24c6'
FROZEN_SCORING_PROTOCOL_V2 = '6718f691dc4a4c58678dc43a488819aff83d83762a12d3a89cfd846078af5286'


def unique_json(raw):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate JSON key in formal quality evidence: {key}')
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=unique_object)


def verify_policy(policy, sha256, product_version):
    expected = {
        'format': POLICY_FORMAT,
        'product_version': FORMAL_VERSION,
        'base_thresholds_sha256': FROZEN_THRESHOLDS_V1,
        'minimum_distinct_autonomous_cases': 12,
        'minimum_cases_per_canonical_domain': 1,
        'single_case_domain_disclosure': 'limited_sample',
    }
    if (product_version != FORMAL_VERSION or sha256 != POLICY_SHA256 or not isinstance(policy, dict)
            or any(type(policy.get(k)) is not type(v) or policy[k] != v for k, v in expected.items())):
        raise ValueError('exact formal 0.18.0 domain coverage policy required')


def formal_domain_coverage(autonomous, coverage, reviews, policy):
    case_ids = {domain: [] for domain in DOMAINS}
    counted, inputs = set(), set()
    for row in autonomous:
        case_id = row['case_id']
        review, approved = reviews[case_id], coverage[case_id]
        domain = approved['domain']
        if (case_id in counted or review['input_sha256'] in inputs or domain not in case_ids
                or review['independent_review'] is not True or review['decision'] != 'supports_responsibility_draft'
                or review['structured_label'] is None or approved['assistance'] != 'autonomous'
                or row['gaps'] or row['baseline'] is None or row['candidate'] is None):
            raise ValueError('formal coverage requires unique independently admitted scorable autonomous cases')
        counted.add(case_id)
        inputs.add(review['input_sha256'])
        case_ids[domain].append(case_id)
    case_ids = {domain: sorted(ids) for domain, ids in case_ids.items()}
    counts = {domain: len(ids) for domain, ids in case_ids.items()}
    disclosure = {
        'product_version': FORMAL_VERSION,
        'coverage_policy_sha256': POLICY_SHA256,
        'domain_case_ids': case_ids,
        'limited_sample_domains': [domain for domain, count in counts.items() if count == 1],
    }
    return (counts, disclosure, len(counted) >= policy['minimum_distinct_autonomous_cases'],
            all(n >= policy['minimum_cases_per_canonical_domain'] for n in counts.values()))
