"""Hash-bound, source-only two-arm investigation inputs; no label or edit inference."""
from __future__ import annotations

import json
import re
from pathlib import Path

from cirrodata_skills.investigation_domain_coverage import unique_json
from cirrodata_skills.repair_cycle_bootstrap import sha256_object
from evaluation.review_consumption import digest, paths
from evaluation.investigation_scoring import bound_test_evidence


class BoundReader:
    def __init__(self, root, *, strict_json=False):
        self.decode = unique_json if strict_json else json.loads
        self.root = Path(root).resolve()
        self.bindings = {}

    def read(self, ref, *, raw=False):
        if not isinstance(ref, dict) or set(ref) != {'path', 'sha256'}:
            raise ValueError('explicit path/hash reference required')
        paths([ref['path']])
        if not re.fullmatch(r'[a-f0-9]{64}', ref['sha256']):
            raise ValueError('SHA-256 required')
        path = self.root / ref['path']
        if (path.is_symlink() or not path.resolve().is_relative_to(self.root)
                or not path.is_file() or path.stat().st_size > 4194304):
            raise ValueError('bounded in-root regular material required')
        value = path.read_bytes()
        if digest(value) != ref['sha256']:
            raise ValueError('arm material hash drift')
        if path in self.bindings and self.bindings[path] != ref['sha256']:
            raise ValueError('arm material changed between reads')
        self.bindings[path] = ref['sha256']
        return value if raw else self.decode(value)

    def verify(self):
        for path, sha in self.bindings.items():
            if (path.is_symlink() or not path.resolve().is_relative_to(self.root)
                    or digest(path.read_bytes()) != sha):
                raise ValueError('arm material changed during consumption')


def load_arm(reader, manifest_ref, cases, *, include_test_evidence=False):
    manifest = reader.read(manifest_ref)
    if (set(manifest) != {'format', 'arm', 'cases'}
            or manifest['format'] not in ('investigation-evaluation-arm/v1', 'investigation-evaluation-arm/v2')
            or manifest['arm'] not in ('baseline', 'candidate')
            or not isinstance(manifest['cases'], dict)
            or set(manifest['cases']) != set(cases)):
        raise ValueError('complete arm attempt inventory required')
    out = {}
    for cid, ref in manifest['cases'].items():
        if (set(ref) != {'control_commit', 'input', 'contract', 'report', 'result', 'outcome','provenance'}
                or not re.fullmatch(r'[a-f0-9]{40}', ref['control_commit'])
                or ref['outcome'] not in ('report_produced', 'blocked', 'unavailable')):
            raise ValueError('arm attempt fields invalid')
        case = cases[cid]
        provenance=ref['provenance']
        historical_extension = (isinstance(provenance, dict) and
            provenance.get('kind') == 'historical_extension_result')
        if historical_extension:
            if (set(provenance) != {'kind', 'inventory'} or
                    manifest['format'] != 'investigation-evaluation-arm/v2' or
                    case.get('registration_scope') != 'historical_development_not_held_out'):
                raise ValueError('result provenance requires explicitly registered historical extension')
        elif not isinstance(provenance,dict) or set(provenance) != {'summary','inventory'}:
            raise ValueError('original arm provenance required')
        summary = reader.read(provenance['summary']) if not historical_extension else None
        inventory=reader.read(provenance['inventory'])
        if summary is not None and summary.get('control_commit') != ref['control_commit']:
            raise ValueError('arm control commit differs from archived provenance')
        records = [r for r in summary.get('cases',[]) if r.get('case_id')==cid] if summary else None
        if records is not None and len(records)!=1:
            raise ValueError('arm provenance case missing or duplicated')
        listed=inventory.get('files',[])
        if len(listed)!=len({r['path'] for r in listed}):
            raise ValueError('ambiguous original inventory')
        inventory_parent=Path(provenance['inventory']['path']).parent
        listed={str(inventory_parent/r['path']):r for r in listed}
        for binding in (provenance.get('summary'),ref['contract'],ref['report'],ref['result']):
            if binding is None:continue
            item=listed.get(binding['path'])
            if item is None or item['sha256']!=binding['sha256']:
                raise ValueError('arm binding absent from original inventory')
        raw = reader.read(ref['input'], raw=True)
        if digest(raw) != case['input_sha256']:
            raise ValueError('arm raw input differs from frozen case')
        report = reader.read(ref['report']) if ref['report'] is not None else None
        contract = reader.read(ref['contract']) if ref['contract'] is not None else None
        result = reader.read(ref['result']) if ref['result'] is not None else None
        if historical_extension:
            from evaluation.investigation_extensions import validate_result_provenance
            validate_result_provenance(result, ref, case)
        context, budget, query, test_evidence = [], None, None, []
        if report is not None:
            if (report.get('schema_version') not in ('cirrodata.localization-investigation/v1',
                                                    'cirrodata.localization-investigation/v2')
                    or report.get('mode') != 'investigation_only'
                    or report.get('baseline_commit') != case['baseline_commit']
                    or any(report.get(k) != [] for k in ('allowed_files','allowed_test_files','required_tests'))
                    or report.get('automatic_mutation_authorized') is not False):
                raise ValueError('read-only report baseline or permission drift')
            selected = report.get('files')
            if not isinstance(selected, list) or len(selected) > 128:
                raise ValueError('bounded report files required')
            paths([item['path'] for item in selected])
            for item in selected:
                if (not re.fullmatch(r'[a-f0-9]{40}', item.get('blob_id', ''))
                        or item.get('editable') is not False
                        or item.get('kind') not in ('source','test')):
                    raise ValueError('exact read-only context required')
                context.append({k:item[k] for k in ('path','blob_id','kind')})
            if include_test_evidence:
                test_evidence = bound_test_evidence(selected)
            budget = {k:report['budget'][k] for k in
                      ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes')}
            if (any(type(value) is not int or value < 1 for value in budget.values())
                    or len(selected) > budget['max_files']):
                raise ValueError('positive bounded report budgets required')
            if records is not None and records[0].get('report_sha256',ref['report']['sha256']) != ref['report']['sha256']:
                raise ValueError('report differs from original control provenance')
        if contract is not None:
            binding = {k:contract[k] for k in ('run_id','workspace','run_dir','input_root','query',
                         'repository','evidence','allowed_read_roots','source_policy')}
            if (contract.get('schema_version') != 'cirrodata.repair-cycle-input/v1'
                    or contract.get('status') != 'ready'
                    or contract.get('binding_sha256') != sha256_object(binding)
                    or contract['repository']['base_sha'] != case['baseline_commit']
                    or contract['repository']['head_sha'] != case['baseline_commit']
                    or contract['source_policy'] != {'filesystem_discovery_allowed':False,
                        'prior_run_used':False,'prior_candidate_used':False,'historical_fix_used':False}
                    or len(contract['evidence']) != 1
                    or contract['evidence'][0]['sha256'] != digest(raw)
                    or contract['evidence'][0]['size'] != len(raw)):
                raise ValueError('arm contract binding drift')
            query = contract['query']
            if report is not None and (report['run_id'] != contract['run_id']
                                       or report['input_sha256'] != ref['contract']['sha256']):
                raise ValueError('report/contract binding drift')
        if ref['outcome'] == 'report_produced' and (report is None or contract is None):
            raise ValueError('produced report requires original contract')
        if ref['outcome'] == 'blocked':
            if (report is not None or contract is None or not result
                    or result.get('case_id') != cid or result.get('outcome') != 'blocked'
                    or not result.get('error') or result.get('input_sha256') != digest(raw)
                    or result.get('baseline_commit') != case['baseline_commit']):
                raise ValueError('blocked attempt requires original bound failure')
        if ref['outcome'] == 'unavailable' and result is None and report is None:
            raise ValueError('unavailable attempt requires retained evidence')
        out[cid] = {'outcome':ref['outcome'], 'control_commit':ref['control_commit'],
                    'context':context, 'budget':budget, 'query':query, 'test_evidence':test_evidence,
                    'report_sha256':ref['report']['sha256'] if ref['report'] else None,
                    'input_sha256':digest(raw), 'baseline_commit':case['baseline_commit']}
    reader.verify()
    return manifest['arm'], out


def compare_arms(reader, baseline_ref, candidate_ref, cases, *, include_test_evidence=False):
    left_name, left = load_arm(reader, baseline_ref, cases, include_test_evidence=include_test_evidence)
    right_name, right = load_arm(reader, candidate_ref, cases, include_test_evidence=include_test_evidence)
    if (left_name, right_name) != ('baseline','candidate'):
        raise ValueError('explicit baseline/candidate arms required')
    rows = {}
    for cid in cases:
        a,b = left[cid],right[cid]
        gaps = []
        if 'unavailable' in (a['outcome'],b['outcome']):
            gaps.append('original_contract_or_attempt_unavailable')
        if a['query'] is not None and b['query'] is not None and a['query'] != b['query']:
            gaps.append('query_mismatch')
        if a['budget'] is not None and b['budget'] is not None and a['budget'] != b['budget']:
            gaps.append('initial_budget_mismatch')
        blobs = {}
        for item in a['context'] + b['context']:
            if item['path'] in blobs and blobs[item['path']] != item['blob_id']:
                raise ValueError('same-baseline context blob mismatch between arms')
            blobs[item['path']] = item['blob_id']
        rows[cid] = {'baseline':a,'candidate':b,'comparison_gaps':gaps,
                     'unclassified_context':[{ 'path':p,'blob_id':blobs[p],
                         'classification':'unreviewed'} for p in sorted(blobs)]}
    reader.verify()
    return rows
