"""0.18 release quality binding; an engineering pass cannot replace evaluation."""
import hashlib
import json
import math
from pathlib import Path
import re

import yaml

from cirrodata_skills.investigation_domain_coverage import (
    DOMAINS, FORMAL_VERSION, FROZEN_SCORING_PROTOCOL_V2 as PROTOCOL_SHA,
    FROZEN_THRESHOLDS_V1 as THRESHOLDS_SHA, unique_json, verify_policy,
)
from cirrodata_skills.release_binding import HISTORICAL_ATTEMPT_EXCEPTION, candidate_binding, exception_plan_source, git
CHECKS = {'reviewed_real_cases', 'six_domain_coverage', 'rule_uncovered_families',
    'cross_layer_families', 'all_supported_cases_consumed', 'reviewed_useful_uncovered_families',
    'recall_threshold', 'recall_non_regression', 'unrelated_non_regression'}
EXCEPTION_CASE = 'community-66024-v1'
EXCEPTION_CHECK = 'all_supported_cases_consumed'
EXCEPTION_ASSESSED_COMMIT = '469493f7d796a838670a18af648e8121fe84c025'
EXCEPTION_PROOF = '8581106980849cd0a5f301511d227c903a38fb3baf486d91674053ee6ab2a709'
EXCEPTION_SCORE = '85409a0ec76c9898c78d2d39d0951ff647bdce3f8c3264ed72587ff45c16ebeb'
EXCEPTION_DECISION = '6bebc4b6ec08de38ec66f8ef70f37f80dbfd42f060aacf451764485c0eef9414'
EXCEPTION_RELEASE_PATHS = {
    'cirrodata_skills/release_binding.py', 'cirrodata_skills/release_investigation_quality.py',
    'scripts/release_readiness.py', 'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md',
    'release/team-trial-plan.yaml', 'docs/v0.18.0-release-notes.md', 'CHANGELOG.md',
    'tests/test_release_66024_exception.py',
}


def exception_binding(root, plan, binding):
    source = exception_plan_source(root, plan)
    actual = candidate_binding(root, source)
    # Pending work can be inspected without signatures. An explicit binding
    # may name an ancestor only under the existing finalization rules.
    if binding:
        if (set(binding) != set(actual) or binding['schema_version'] != actual['schema_version']
                or binding['product_fingerprint'] != actual['product_fingerprint']
                or not re.fullmatch('[a-f0-9]{40}', binding['candidate_commit'])):
            raise ValueError('historical-attempt exception candidate binding drift')
        git(root, 'merge-base', '--is-ancestor', binding['candidate_commit'], 'HEAD')
        from cirrodata_skills.release_binding import fingerprint
        if fingerprint(root, binding['candidate_commit'], source) != binding['product_fingerprint']:
            raise ValueError('historical-attempt exception candidate is not the bound Git plan')
    else:
        binding = actual
    git(root, 'merge-base', '--is-ancestor', EXCEPTION_ASSESSED_COMMIT, binding['candidate_commit'])
    changed = set(git(root, 'diff', '--name-only', '--no-renames', '-z',
                      EXCEPTION_ASSESSED_COMMIT, 'HEAD').decode().split('\0')) - {''}
    if not changed <= EXCEPTION_RELEASE_PATHS:
        raise ValueError('historical-attempt exception cannot transfer to changed assessed product content')
    return binding


def validate_exception_score(quality):
    checks = quality['checks']
    rows = [row for row in quality['cases'] if row['case_id'] == EXCEPTION_CASE]
    if (quality['status'] != 'blocked' or set(checks) != CHECKS or checks[EXCEPTION_CHECK] is not False
            or quality['unscored_supported_cases'] != [EXCEPTION_CASE]
            or quality['attempt_denominator'] != 20 or quality['independent_supports'] != 13
            or quality['scored_autonomous_cases'] != 12 or len(quality['cases']) != 20
            or quality['extension_metrics'] is not None or len(rows) != 1):
        raise ValueError('historical-attempt exception requires exactly the frozen blocked score and sole missing case')
    case = rows[0]
    if (case['cohort'] != 'extension' or case['baseline_outcome'] != 'unavailable'
            or case['candidate_outcome'] != 'report_produced' or case['baseline'] is not None
            or case['candidate'] is not None or case['unclassified_context_paths'] != []
            or set(case['gaps']) != {'original_contract_or_attempt_unavailable', 'approved_coverage_required'}):
        raise ValueError('historical-attempt exception cannot absorb changed evidence gaps')


def replay_formal_quality(base, proof, quality):
    """Recompute from admitted labels and both frozen arms, without a new investigation."""
    from evaluation.investigation_quality import evaluate
    from evaluation.investigation_arms import BoundReader
    from evaluation.investigation_frozen_cohort import read_frozen_cohort

    replay = proof['coverage_replay']
    required = {'packet_root', 'repositories', 'historical_proof'}
    optional = {'structured_labels', 'coverage', 'review_batch', 'review_receipt', 'extension_inventory'}
    if not isinstance(replay, dict) or not required <= set(replay) <= required | optional:
        raise ValueError('bounded formal quality replay inputs required')
    reader = BoundReader(base, strict_json=True)
    history = read_frozen_cohort(reader, replay['historical_proof'])
    if (len(proof['input_locks']) != 3 or {ref['sha256'] for ref in proof['input_locks']} != history['locks']
            or quality.get('historical_proof_sha256') != replay['historical_proof']['sha256']):
        raise ValueError('formal proof must retain the three frozen locks and exact historical proof')
    if proof['baseline_manifest']['sha256'] != history['baseline_sha256']:
        raise ValueError('formal proof requires the frozen historical baseline attempts')
    reader.verify()
    packet = Path(replay['packet_root'])
    if packet.is_absolute() or '..' in packet.parts or not (base / packet).resolve().is_relative_to(base.resolve()):
        raise ValueError('review packet must stay in the quality evidence directory')
    original_locks = [ref for ref in proof['input_locks'] if ref['sha256'] == quality['original_input_lock_sha256']]
    if len(original_locks) != 1:
        raise ValueError('formal quality replay requires a unique original input lock')
    repositories = replay['repositories']
    if (not isinstance(repositories, dict) or not repositories
            or any(not re.fullmatch('[a-f0-9]{40}', commit) or not isinstance(path, str) or not path.strip()
                   for commit, path in repositories.items())):
        raise ValueError('formal quality replay requires explicit exact source checkouts')
    labels = replay.get('structured_labels')
    if labels is not None and labels not in proof['labels']:
        raise ValueError('structured label replay reference must be in the proof')
    report = evaluate(base, base / packet, base / proof['review_summary']['path'], proof['review_summary']['sha256'],
        proof['baseline_manifest'], proof['candidate_manifest'], proof['thresholds'], original_locks[0],
        structured_path=base / labels['path'] if labels else None,
        structured_sha=labels['sha256'] if labels else None, coverage_ref=replay.get('coverage'),
        repositories={commit: base / path for commit, path in repositories.items()},
        review_batch_ref=replay.get('review_batch'), review_receipt_ref=replay.get('review_receipt'),
        extension_inventory_ref=replay.get('extension_inventory'),
        scoring_protocol_ref=proof['scoring_protocol'], product_version=FORMAL_VERSION,
        coverage_policy_ref=proof['coverage_policy'], historical_proof_ref=replay['historical_proof'])
    if report != quality:
        raise ValueError('formal quality report differs from replay of independent case and paired evidence')


def validate_quality(root: Path, plan_path: Path, *, fragment_assets=None):
    version = (root/'VERSION').read_text().strip()
    if version in {'0.19.1', '0.19.2'}:
        from evaluation.fragment_release_quality import verify
        return verify(root, plan_path, fragment_assets)
    if version == '0.19.0':
        from .scope_quality import verify_quality
        return verify_quality(root, plan_path)
    if version == '0.18.1':
        from .patch_quality import verify
        return verify(root, plan_path)
    if re.fullmatch(r'0\.(?:[0-9]|1[0-7])\.\d+(?:rc\d+)?', version) is None and version not in {'0.18.0', '0.18.0rc1'}:
        return {'status': 'blocked', 'errors': ['no release quality policy for ' + version]}
    if not re.match(r'^0\.18(?:\.|$)', version):
        return {'status': 'not_applicable_to_this_version', 'errors': []}
    formal = version == FORMAL_VERSION
    decode = unique_json if formal else json.loads
    try:
        plan = yaml.safe_load(plan_path.read_text())
        exception = 'release_quality_exception' in plan or 'release_quality_exception_decision' in plan
        if exception and (not formal or plan.get('release_quality_exception') != HISTORICAL_ATTEMPT_EXCEPTION):
            raise ValueError('historical-attempt exception is limited to the declared 0.18.0 profile')
        reference = plan.get('investigation_quality')
        if not isinstance(reference, dict) or set(reference) != {'path', 'sha256'}:
            raise ValueError('0.18 requires a hash-bound investigation_quality reference in the approved trial plan')
        proof_path = Path(reference['path'])
        if not proof_path.is_absolute():
            proof_path = root/proof_path
        base = proof_path.absolute().parent
        consumed, total_bytes = {}, 0

        def read_path(path, expected):
            nonlocal total_bytes
            if (path.is_symlink() or not path.is_file() or path.stat().st_size > 16777216
                    or not isinstance(expected, str) or not re.fullmatch('[a-f0-9]{64}', expected)):
                raise ValueError('quality reference is not a bounded regular hash-bound file')
            raw = path.read_bytes(); total_bytes += len(raw)
            if total_bytes > 67108864 or hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError('quality evidence hash or total metadata budget mismatch')
            consumed[path] = expected
            return raw

        def read(ref):
            if not isinstance(ref, dict) or set(ref) != {'path', 'sha256'}:
                raise ValueError('quality evidence requires path and SHA-256')
            relative = Path(ref['path'])
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('quality evidence must stay inside its exported evidence directory')
            path = base/relative
            if not path.resolve().is_relative_to(base.resolve()):
                raise ValueError('quality evidence escapes its exported directory')
            return read_path(path, ref['sha256'])

        proof = decode(read_path(proof_path, reference['sha256']))
        if ('coverage_policy' in proof or 'coverage_replay' in proof) and not formal:
            raise ValueError('formal coverage evidence is only applicable to the exact 0.18.0 release')
        if formal and not {'coverage_policy', 'coverage_replay'} <= proof.keys():
            raise ValueError('formal 0.18.0 requires hash-bound coverage policy and replay inputs')
        binding = plan.get('candidate_binding', {})
        assessed_commit = binding.get('candidate_commit')
        if exception:
            decision = plan['release_quality_exception_decision']
            if (set(decision) != {'path', 'sha256'} or decision['sha256'] != EXCEPTION_DECISION
                    or reference['sha256'] != EXCEPTION_PROOF or proof['quality_report']['sha256'] != EXCEPTION_SCORE
                    or proof['candidate_binding']['candidate_commit'] != EXCEPTION_ASSESSED_COMMIT):
                raise ValueError('historical-attempt exception decision, proof or frozen score mismatch')
            read_path(root / decision['path'], decision['sha256'])
            binding = exception_binding(root, plan, binding)
            assessed_commit = EXCEPTION_ASSESSED_COMMIT
        if (proof.get('format') != 'cirrodata.release-investigation-quality/v1'
                or (not exception and proof.get('candidate_binding') != binding)
                or not re.fullmatch('[a-f0-9]{40}', str(binding.get('candidate_commit', '')))):
            raise ValueError('quality proof is not bound to the approved accurate candidate')
        quality = decode(read(proof['quality_report']))
        refs = {'candidate_manifest': 'candidate_manifest_sha256', 'baseline_manifest': 'baseline_manifest_sha256',
                'review_summary': 'summary_sha256', 'thresholds': 'thresholds_sha256', 'scoring_protocol': 'scoring_protocol_sha256'}
        data = {}
        for name, field in refs.items():
            if proof[name]['sha256'] != quality.get(field):
                raise ValueError('quality report reference mismatch: '+name)
            data[name] = decode(read(proof[name]))
        if proof['thresholds']['sha256'] != THRESHOLDS_SHA or proof['scoring_protocol']['sha256'] != PROTOCOL_SHA:
            raise ValueError('0.18 requires the unchanged thresholds-v1 and approved separated scoring protocol')
        disclosure = {}
        if formal:
            policy_ref = proof['coverage_policy']
            policy = decode(read(policy_ref))
            verify_policy(policy, policy_ref['sha256'], version)
            if quality.get('product_version') != version or quality.get('coverage_policy_sha256') != policy_ref['sha256']:
                raise ValueError('formal quality report has a different product version or coverage policy')
            min_cases = policy['minimum_distinct_autonomous_cases']
            min_per_domain = policy['minimum_cases_per_canonical_domain']
        else:
            if 'coverage_policy_sha256' in quality:
                raise ValueError('formal coverage report cannot be used in the legacy quality proof')
            min_cases = data['thresholds']['prerequisites']['reviewed_real_cases_min']
            min_per_domain = data['thresholds']['prerequisites']['cases_per_group_min']
        if exception:
            validate_exception_score(quality)
        required_checks = CHECKS - {EXCEPTION_CHECK} if exception else CHECKS
        if (quality.get('format') != 'investigation-paired-quality/v2'
                or (not exception and quality.get('status') != 'passed')
                or quality.get('quality_metrics_calculated') is not True
                or not CHECKS <= set(quality.get('checks', {}))
                or any(quality['checks'][key] is not True for key in required_checks)
                or quality.get('prediction_input') is not False
                or quality.get('automatic_mutation_authorized') is not False
                or quality.get('allowed_files') != [] or quality.get('required_tests') != []):
            raise ValueError('investigation quality is missing, incomplete, blocked or failed')
        metrics=quality['original_metrics'];gates=data['thresholds']['gates']
        numbers=[metrics['candidate']['responsibility_group_recall'],metrics['recall_delta'],metrics['unrelated_context_delta']]
        domains = quality['domain_counts']
        if (not isinstance(domains, dict) or set(domains) != set(DOMAINS)
                or any(type(n) is not int or n < 0 for n in domains.values())
                or sum(domains.values()) != quality['scored_autonomous_cases']):
            raise ValueError('quality coverage must count the six canonical domains exactly')
        if (any(type(n) not in (int,float) or not math.isfinite(n) for n in numbers)
                or not 0<=numbers[0]<=1 or any(not -1<=n<=1 for n in numbers[1:])
                or numbers[0]<gates['responsibility_group_recall_min']
                or numbers[1]<gates['responsibility_group_recall_vs_same_input_baseline_min_delta']
                or numbers[2]>gates['unrelated_context_fraction_vs_same_input_baseline_max_delta']
                or type(quality['scored_autonomous_cases']) is not int
                or quality['scored_autonomous_cases'] < min_cases
                or not all(count >= min_per_domain for count in domains.values())
                or quality.get('scoring_protocol')!=data['scoring_protocol']):
            raise ValueError('quality metrics do not satisfy the selected 0.18 quality policy')
        cases = data['candidate_manifest']['cases']
        if (not isinstance(cases, dict) or not cases
                or not quality['scored_autonomous_cases']<=len(cases)
                or sum(bool(row.get('report')) for row in cases.values())<quality['scored_autonomous_cases']
                or any(row.get('control_commit') != assessed_commit for row in cases.values())):
            raise ValueError('quality predictions belong to a stale or mixed control candidate')
        locked = set()
        for name in ('input_locks', 'labels'):
            refs_list = proof[name]
            if not isinstance(refs_list, list) or not 1 <= len(refs_list) <= 64:
                raise ValueError('quality proof requires bounded input locks and label evidence')
            for ref in refs_list:
                value = decode(read(ref))
                if name == 'input_locks':
                    for row in value['cases']:
                        if formal and row['case_id'] in locked:
                            raise ValueError('formal input locks contain a duplicate case identity')
                        locked.add(row['case_id'])
        if locked != set(cases) or quality.get('attempt_denominator') != len(cases):
            raise ValueError('quality attempt denominator or locked cases differ from predictions')
        # Preserve all original read/report evidence, including unscored attempts.
        for case_id,row in cases.items():
            contract=decode(read(row['contract'])) if row.get('contract') else None
            for key in ('input', 'contract', 'report', 'result'):
                if row.get(key):
                    raw = read(row[key])
                    if key == 'report':
                        report = decode(raw)
                        budget = report['budget']
                        limits = {'max_files':11,'max_terms':12,'max_inspected_files':64,'max_blob_bytes':65536,'max_source_bytes':262144}
                        if (any(type(budget.get(k)) is not int or budget[k] != v for k,v in limits.items())
                                or any(type(budget.get(k)) is not int or not 0 <= budget[k] <= limit
                                       for k,limit in (('inspected_bytes',262144),('total_search_probes',12)))):
                            raise ValueError('quality initial prediction budget mismatch')
                        if (contract is None or report.get('input_sha256')!=row['contract']['sha256']
                                or report.get('run_id')!=case_id
                                or report.get('baseline_commit')!=contract['repository']['base_sha']
                                or report.get('automatic_mutation_authorized') is not False
                                or any(report.get(k)!=[] for k in ('allowed_files','allowed_test_files','required_tests'))):
                            raise ValueError('quality prediction input/baseline/authority binding mismatch')
            for key, ref in row.get('provenance', {}).items():
                if formal and key == 'kind' and ref == 'historical_extension_result':
                    continue
                read(ref)
        if formal:
            replay_formal_quality(base, proof, quality)
            disclosure = {'product_version': version, 'coverage_policy_sha256': policy_ref['sha256'],
                          'domain_counts': domains, 'limited_sample_domains': quality['limited_sample_domains']}
        if any(path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != h for path,h in consumed.items()):
            raise ValueError('quality evidence changed during verification')
        if exception:
            disclosure['release_exception'] = {'profile': HISTORICAL_ATTEMPT_EXCEPTION, 'case_id': EXCEPTION_CASE,
                'check': EXCEPTION_CHECK, 'original_check': False, 'original_quality_status': quality['status'],
                'assessed_commit': EXCEPTION_ASSESSED_COMMIT, 'decision_sha256': EXCEPTION_DECISION,
                'historical_proof_sha256': quality['historical_proof_sha256'],
                'original_attempt_denominator': quality['attempt_denominator'],
                'original_supported_cases': quality['independent_supports'],
                'original_scored_autonomous_cases': quality['scored_autonomous_cases'],
                'product_fingerprint': binding['product_fingerprint']}
        return {'status':'passed_with_exception' if exception else 'passed',
            'errors':[], 'candidate_commit':binding['candidate_commit'],
            'proof_sha256':reference['sha256'], 'quality_report_sha256':proof['quality_report']['sha256'],
            'thresholds_sha256':THRESHOLDS_SHA, 'scoring_protocol_sha256':PROTOCOL_SHA,
            'inputs_sha256':[r['sha256'] for r in proof['input_locks']],
            'labels_sha256':[r['sha256'] for r in proof['labels']], **disclosure}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError) as exc:
        return {'status':'blocked','errors':['0.18 investigation quality binding: '+str(exc)]}
