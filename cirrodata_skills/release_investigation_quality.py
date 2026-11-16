"""0.18 release quality binding; an engineering pass cannot replace evaluation."""
import hashlib
import json
import math
from pathlib import Path
import re

import yaml

THRESHOLDS_SHA = '12752260572ee8ae0d9cbaba0420d692e078ab6451e358f66c3284695e0d24c6'
PROTOCOL_SHA = '6718f691dc4a4c58678dc43a488819aff83d83762a12d3a89cfd846078af5286'
CHECKS = {'reviewed_real_cases', 'six_domain_coverage', 'rule_uncovered_families',
    'cross_layer_families', 'all_supported_cases_consumed', 'reviewed_useful_uncovered_families',
    'recall_threshold', 'recall_non_regression', 'unrelated_non_regression'}
DOMAINS = {'FE analysis/rewrite', 'BE scalar/execution', 'LOAD/protocol',
    'storage/recovery', 'catalog/schema-change', 'auth/transaction'}


def validate_quality(root: Path, plan_path: Path):
    version = (root/'VERSION').read_text().strip()
    if not re.match(r'^0\.18(?:\.|$)', version):
        return {'status': 'not_applicable_to_this_version', 'errors': []}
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

        proof = json.loads(read_path(proof_path, reference['sha256']))
        binding = plan.get('candidate_binding', {})
        if (proof.get('format') != 'cirrodata.release-investigation-quality/v1'
                or proof.get('candidate_binding') != binding
                or not re.fullmatch('[a-f0-9]{40}', str(binding.get('candidate_commit', '')))):
            raise ValueError('quality proof is not bound to the approved accurate candidate')
        quality = json.loads(read(proof['quality_report']))
        refs = {'candidate_manifest': 'candidate_manifest_sha256', 'baseline_manifest': 'baseline_manifest_sha256',
                'review_summary': 'summary_sha256', 'thresholds': 'thresholds_sha256', 'scoring_protocol': 'scoring_protocol_sha256'}
        data = {}
        for name, field in refs.items():
            if proof[name]['sha256'] != quality.get(field):
                raise ValueError('quality report reference mismatch: '+name)
            data[name] = json.loads(read(proof[name]))
        if proof['thresholds']['sha256'] != THRESHOLDS_SHA or proof['scoring_protocol']['sha256'] != PROTOCOL_SHA:
            raise ValueError('0.18 requires the unchanged thresholds-v1 and approved separated scoring protocol')
        if (quality.get('format') != 'investigation-paired-quality/v2' or quality.get('status') != 'passed'
                or quality.get('quality_metrics_calculated') is not True
                or not CHECKS <= set(quality.get('checks', {}))
                or any(quality['checks'][key] is not True for key in CHECKS)
                or quality.get('prediction_input') is not False
                or quality.get('automatic_mutation_authorized') is not False
                or quality.get('allowed_files') != [] or quality.get('required_tests') != []):
            raise ValueError('investigation quality is missing, incomplete, blocked or failed')
        metrics=quality['original_metrics'];gates=data['thresholds']['gates'];prerequisites=data['thresholds']['prerequisites']
        numbers=[metrics['candidate']['responsibility_group_recall'],metrics['recall_delta'],metrics['unrelated_context_delta']]
        domains = quality['domain_counts']
        if (not isinstance(domains, dict) or set(domains) != DOMAINS
                or any(type(n) is not int or n < 0 for n in domains.values())
                or sum(domains.values()) != quality['scored_autonomous_cases']):
            raise ValueError('quality coverage must count the six canonical domains exactly')
        if (any(type(n) not in (int,float) or not math.isfinite(n) for n in numbers)
                or not 0<=numbers[0]<=1 or any(not -1<=n<=1 for n in numbers[1:])
                or numbers[0]<gates['responsibility_group_recall_min']
                or numbers[1]<gates['responsibility_group_recall_vs_same_input_baseline_min_delta']
                or numbers[2]>gates['unrelated_context_fraction_vs_same_input_baseline_max_delta']
                or type(quality['scored_autonomous_cases']) is not int
                or quality['scored_autonomous_cases']<prerequisites['reviewed_real_cases_min']
                or sum(type(n) is int and n>=prerequisites['cases_per_group_min']
                       for n in quality['domain_counts'].values())<prerequisites['domain_groups_min']
                or quality.get('scoring_protocol')!=data['scoring_protocol']):
            raise ValueError('quality metrics do not satisfy the unchanged v1 protocol')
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
                value = json.loads(read(ref))
                if name == 'input_locks':
                    locked.update(row['case_id'] for row in value['cases'])
        if locked != set(cases) or quality.get('attempt_denominator') != len(cases):
            raise ValueError('quality attempt denominator or locked cases differ from predictions')
        # Preserve all original read/report evidence, including unscored attempts.
        for case_id,row in cases.items():
            contract=json.loads(read(row['contract'])) if row.get('contract') else None
            for key in ('input', 'contract', 'report', 'result'):
                if row.get(key):
                    raw = read(row[key])
                    if key == 'report':
                        report = json.loads(raw)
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
            for ref in row.get('provenance', {}).values():
                read(ref)
        if any(path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != h for path,h in consumed.items()):
            raise ValueError('quality evidence changed during verification')
        return {'status':'passed', 'errors':[], 'candidate_commit':binding['candidate_commit'],
            'proof_sha256':reference['sha256'], 'quality_report_sha256':proof['quality_report']['sha256'],
            'thresholds_sha256':THRESHOLDS_SHA, 'scoring_protocol_sha256':PROTOCOL_SHA,
            'inputs_sha256':[r['sha256'] for r in proof['input_locks']],
            'labels_sha256':[r['sha256'] for r in proof['labels']]}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError) as exc:
        return {'status':'blocked','errors':['0.18 investigation quality binding: '+str(exc)]}
