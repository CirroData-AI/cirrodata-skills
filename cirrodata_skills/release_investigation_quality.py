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
CHECKS = {'reviewed_real_cases', 'six_domain_coverage', 'rule_uncovered_families',
    'cross_layer_families', 'all_supported_cases_consumed', 'reviewed_useful_uncovered_families',
    'recall_threshold', 'recall_non_regression', 'unrelated_non_regression'}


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


def validate_quality(root: Path, plan_path: Path):
    version = (root/'VERSION').read_text().strip()
    if not re.match(r'^0\.18(?:\.|$)', version):
        return {'status': 'not_applicable_to_this_version', 'errors': []}
    formal = version == FORMAL_VERSION
    decode = unique_json if formal else json.loads
    try:
        plan = yaml.safe_load(plan_path.read_text())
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
        if (proof.get('format') != 'cirrodata.release-investigation-quality/v1'
                or proof.get('candidate_binding') != binding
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
        if (quality.get('format') != 'investigation-paired-quality/v2' or quality.get('status') != 'passed'
                or quality.get('quality_metrics_calculated') is not True
                or not CHECKS <= set(quality.get('checks', {}))
                or any(quality['checks'][key] is not True for key in CHECKS)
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
                or any(row.get('control_commit') != binding['candidate_commit'] for row in cases.values())):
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
        return {'status':'passed', 'errors':[], 'candidate_commit':binding['candidate_commit'],
            'proof_sha256':reference['sha256'], 'quality_report_sha256':proof['quality_report']['sha256'],
            'thresholds_sha256':THRESHOLDS_SHA, 'scoring_protocol_sha256':PROTOCOL_SHA,
            'inputs_sha256':[r['sha256'] for r in proof['input_locks']],
            'labels_sha256':[r['sha256'] for r in proof['labels']], **disclosure}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError) as exc:
        return {'status':'blocked','errors':['0.18 investigation quality binding: '+str(exc)]}
