"""Bind formal release scoring to the full historical RC1 review cohort."""

from pathlib import Path

HISTORICAL_PROOF_SHA256 = '5245f73fb3ef3cc2cc97fec6b52c55d569d8c724aedbc81b619fc8ec314840f0'
AUTHORIZATION_CASE = 'community-66024-v1'
AUTHORIZATION_REPORT_SHA256 = 'c99b2e88528cbb220404ef62b920331dade384f69abc1cf1df766ff34ee540db'
AUTHORIZATION_CONTRACT_SHA256 = 'caa372606bbd10c976665746ecb2c9994020fc4817fe217dca2bd583d5953979'
REVIEW_FORMATS = {
    'investigation-structured-labels/v1': 'structured_labels',
    'investigation-quality-coverage/v1': 'coverage',
    'review-delta-batch/v1': 'review_batch',
    'review-delta-receipt/v1': 'review_receipt',
}


def read_frozen_cohort(reader, reference):
    if reference['sha256'] != HISTORICAL_PROOF_SHA256:
        raise ValueError('exact independently reviewed RC1 proof required for the formal cohort')
    proof = reader.read(reference)
    original_directory = Path(reference['path']).parent

    def read(ref):
        return reader.read({**ref, 'path': (original_directory / ref['path']).as_posix()})

    if proof.get('format') != 'cirrodata.release-investigation-quality/v1' or len(proof['input_locks']) != 3:
        raise ValueError('historical quality proof does not bind the three frozen input locks')
    by_case = {}
    locks = []
    for lock_ref in proof['input_locks']:
        locks.append(lock_ref['sha256'])
        for row in read(lock_ref)['cases']:
            case_id = row['case_id']
            if case_id in by_case:
                raise ValueError('duplicate case in the historical input locks')
            input_sha256 = row['sha256'] if 'sha256' in row else row['input']['sha256']
            by_case[case_id] = (row['baseline_commit'], input_sha256)
    prior = read(proof['quality_report'])
    rows = {row['case_id']: row for row in prior['cases']}
    if (len(set(locks)) != 3 or len(by_case) != 20 or AUTHORIZATION_CASE not in by_case
            or prior['attempt_denominator'] != 20 or len(prior['cases']) != 20 or set(rows) != set(by_case)
            or AUTHORIZATION_CASE not in prior['unscored_supported_cases']):
        raise ValueError('exact historical twenty-case cohort, including supported #66024, required')
    supported = {case for case, row in rows.items() if row['candidate'] is not None} | set(prior['unscored_supported_cases'])
    if len(supported) != prior['independent_supports'] or not supported <= set(by_case):
        raise ValueError('frozen independent support is inconsistent with the historical cohort')

    baseline_ref = proof['baseline_manifest']
    attempts = read(baseline_ref)['cases']
    original_attempt = attempts[AUTHORIZATION_CASE]
    original_report = original_attempt['report']
    if (set(attempts) != set(by_case) or original_attempt['outcome'] != 'unavailable'
            or original_attempt['contract'] is not None or original_report['sha256'] != AUTHORIZATION_REPORT_SHA256
            or read(original_report).get('input_sha256') != AUTHORIZATION_CONTRACT_SHA256
            or original_attempt['input']['sha256'] != by_case[AUTHORIZATION_CASE][1]):
        raise ValueError('exact frozen #66024 report and unavailable historical attempt required')

    review_refs = {}
    for ref in proof['labels']:
        kind = REVIEW_FORMATS.get(read(ref).get('format'))
        if kind:
            if kind in review_refs:
                raise ValueError('ambiguous independently reviewed historical material')
            review_refs[kind] = ref['sha256']
    if not {'review_batch', 'review_receipt'} <= review_refs.keys():
        raise ValueError('historical proof must include the approved review batch and receipt')
    review_refs['extension_inventory'] = prior['extension_inventory']['reference']['sha256']
    return {'cases': by_case, 'independently_supported': supported, 'locks': set(locks),
            'summary_sha256': proof['review_summary']['sha256'], 'review_refs': review_refs,
            'baseline_sha256': baseline_ref['sha256']}


def verify_frozen_reviews(frozen, summary_sha, sources, reviews):
    if summary_sha != frozen['summary_sha256']:
        raise ValueError('formal scoring requires the frozen independently reviewed summary')
    for name, sha in sources.items():
        if sha != frozen['review_refs'].get(name):
            raise ValueError(f'formal scoring requires the frozen {name} review evidence')
    identities = {row['case_id']: (row['baseline_commit'], row['input_sha256']) for row in reviews}
    if len(identities) != len(reviews) or identities != frozen['cases']:
        raise ValueError('formal scoring must retain all twenty frozen cases and identities')
    supported = {row['case_id'] for row in reviews if row['independent_review'] is True
                 and row['decision'] == 'supports_responsibility_draft'}
    if supported != frozen['independently_supported']:
        raise ValueError('formal scoring must preserve the frozen independent case admissions')
