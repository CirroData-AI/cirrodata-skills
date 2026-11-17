"""Consolidate frozen evidence and exact-package checks; never grant release authority.

This is an evaluation-side view, not a replacement for investigation_quality or
release_readiness. It never reruns predictions or loads private duty labels.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from evaluation.investigation_arms import BoundReader
from evaluation.context_review_return import consume
from cirrodata_skills.release_investigation_quality import THRESHOLDS_SHA, PROTOCOL_SHA, validate_quality


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_first_pass(comparison, followup, status):
    """Reject an assisted hit smuggled into the initial scoring inputs."""
    rows = comparison['original_cases']; metrics = comparison['first_pass']
    require(len(rows) == len({r['case_id'] for r in rows}) == metrics['scorable'], 'original case denominator drift')
    require(all(type(r[k]) is bool for r in rows for k in ('source', 'necessary_test', 'complete')),
            'explicit Boolean source/test/complete results required')
    require(all(r['complete'] == (r['source'] and r['necessary_test']) for r in rows), 'joint completeness drift')
    require(sum(r['complete'] for r in rows) == metrics['complete_hits'] == status['first_pass']['complete_hits'],
            'first-pass hit drift')
    require(followup['old_first_pass_scores_changed'] is False
            and comparison['assisted_followup_merged_into_first_pass'] is False
            and followup['first_pass_complete_hits'] == metrics['complete_hits']
            and followup['first_pass_denominator'] == metrics['scorable'], 'assisted scores cannot enter first pass')
    require(status['first_pass']['noise'] == [metrics['known_unrelated'], metrics['context_count']]
            and followup['first_pass_noise'] == status['first_pass']['noise'], 'first-pass noise binding drift')
    require(not comparison['lost_hits'] and not comparison['physical_budget_expanded'], 'frozen non-regression failed')
    return metrics


def verify_engineering(reader, ref, candidate_commit):
    if ref is None:
        return {'status': 'not_executed', 'candidate_commit': candidate_commit,
                'package': 'not_executed', 'installed_investigation': 'not_executed', 'CI': 'not_executed'}
    result = reader.read(ref)
    expected = {'format', 'candidate_commit', 'channel', 'package_execution', 'release_manifest',
                'installed_probe', 'test_count', 'CI', 'release_authorized'}
    require(set(result) == expected and result['format'] == 'r3-internal-package-evidence/v1',
            'exact engineering receipt fields required; approval receipts are not package evidence')
    require(result['candidate_commit'] == candidate_commit and result['release_authorized'] is False
            and result['channel'] == 'internal_unreleased', 'engineering evidence candidate or authority drift')
    execution = reader.read(result['package_execution']); manifest = reader.read(result['release_manifest'])
    probe = reader.read(result['installed_probe'])
    require(execution['candidate_commit'] == candidate_commit and execution['returncode'] == 0
            and execution['control_clean_before'] is True and execution['control_clean_after'] is True,
            'package execution not passed on exact clean candidate')
    require(manifest['source_commit'] == candidate_commit and manifest['source_dirty'] is False,
            'wheel manifest is stale or dirty')
    require(probe['candidate_commit'] == candidate_commit and probe['status'] == 'passed'
            and probe['wheel_sha256'] == manifest['artifacts'][0]['sha256']
            and probe['installed_only'] is True and probe['resume_read_only'] is True
            and probe['runtime_Doris'] is False and probe['required_tests'] == []
            and probe['allowed_files'] == [], 'installed probe binding or read-only evidence invalid')
    require(result['CI'] == 'not_executed', 'CI needs its own exact-commit evidence, not a package assertion')
    return {'status': 'passed', 'candidate_commit': candidate_commit, 'channel': 'internal_unreleased',
            'package': 'passed', 'installed_investigation': 'passed', 'test_count': result['test_count'],
            'wheel_sha256': probe['wheel_sha256'], 'probe_cost': probe['cost'], 'CI': 'not_executed',
            'approval': 'not_requested_no_old_approval_transfer'}


def summarize(root, manifest_ref, candidate_commit, *, engineering_ref=None):
    root = Path(root).resolve(); reader = BoundReader(root)
    inputs = reader.read(manifest_ref)
    require(inputs['format'] == 'r3-consolidation-inputs/v1', 'unknown consolidation inputs')
    require(re.fullmatch('[a-f0-9]{40}', candidate_commit), 'exact candidate commit required')
    actual = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    require(actual == candidate_commit, 'summary target must be the actual current checkout commit')
    subprocess.run(['git', '-C', str(root), 'merge-base', '--is-ancestor', inputs['source_base_commit'], candidate_commit], check=True)
    for name, digest in inputs['behavior_files'].items():
        reader.read({'path': name, 'sha256': digest}, raw=True)
        original = subprocess.check_output(['git', '-C', str(root), 'show', inputs['source_base_commit'] + ':' + name])
        require(hashlib.sha256(original).hexdigest() == digest, 'behavior binding is not from the frozen source base')
    refs = inputs['refs']; data = {k: reader.read(v, raw=(k == 'r2_checksums')) for k, v in refs.items()}
    require(refs['thresholds']['sha256'] == THRESHOLDS_SHA and refs['scoring_protocol']['sha256'] == PROTOCOL_SHA,
            'unchanged v1 thresholds and approved scoring protocol required')
    checksum_root = Path(refs['r2_checksums']['path']).parent
    for line in data['r2_checksums'].decode().splitlines():
        digest, name = line.split('  ', 1)
        reader.read({'path': str(checksum_root / name), 'sha256': digest}, raw=True)
    state = data['r2_status']; comparison = data['comparison']; followup = data['followup']
    behavior_commit = data['r2_candidate']['commit']
    require(all(obj['candidate_commit'] == behavior_commit for obj in (state, comparison, followup)),
            'mixed behavior snapshots')
    for name, digest in data['r2_candidate']['sha256'].items():
        if name.startswith('cirrodata_skills/'):
            reader.read({'path': name, 'sha256': digest}, raw=True)
    metrics = verify_first_pass(comparison, followup, state)
    lock = {r['case_id']: r for r in data['input_lock']['cases']}
    require({r['case_id'] for r in comparison['cases']} == set(lock) and len(lock) == 20, 'all fixed attempts required')
    report_root = checksum_root / 'checks/indexes-replay/replay/reports'
    for row in comparison['cases']:
        raw = reader.read({'path': str(report_root / (row['case_id'] + '.report.json')),
                           'sha256': row['report_sha256']})
        require(raw['baseline_commit'] == lock[row['case_id']]['baseline'], 'case source baseline drift')
        require(raw['automatic_mutation_authorized'] is False and all(raw[k] == [] for k in
                ('allowed_files', 'allowed_test_files', 'required_tests')), 'prediction authority drift')
    receipt = data['context_receipt']
    context = consume(root, receipt['request'], receipt['frozen_comparison'], receipt['result'])
    require(context['status'] == 'independent_result_consumed', 'completed context review must remain consumed')
    validation = data['validation_receipt']
    for ref in validation['bindings']:
        reader.read(ref, raw=True)
    require(validation['status'] == 'verified_independent_all_arms_miss' and len(validation['rows']) == 3,
            'completed historical validation cannot become pending or inapplicable')
    costs = data['costs']; final_cost = next(r for r in costs['snapshots'] if r['candidate_commit'] == behavior_commit)
    require(final_cost['source_bytes'] == comparison['source_bytes_all20'], 'first-pass cost drift')
    work = data['worklist']; require(work['candidate_commit'] == behavior_commit, 'review worklist snapshot drift')
    for ref in work['materials']:
        reader.read(ref, raw=True)
    engineering = verify_engineering(reader, engineering_ref, candidate_commit)
    gates = data['thresholds']['gates']; first_pass_pass = metrics['complete_hits'] / metrics['scorable'] >= gates['responsibility_group_recall_min']
    historical = [{k: data[name].get(k) for k in ('status', 'scored_autonomous_cases', 'domain_counts', 'checks', 'quality_metrics_calculated')}
                  | {'reference': refs[name], 'scope': 'historical_not_current_candidate'}
                  for name in ('historical_quality', 's4_quality')]
    result = {'format': 'v018-current-readiness/v1', 'candidate_commit': candidate_commit,
        'behavior_snapshot': behavior_commit, 'source_base_commit': inputs['source_base_commit'],
        'behavior_unchanged': True, 'artifact_bindings': refs, 'inputs': manifest_ref,
        'engineering_evidence': engineering_ref,
        'consumer': {'path': 'evaluation/current_readiness.py',
            'sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope': 'evaluation_tool_not_in_installed_wheel'},
        'engineering': engineering,
        'historical_engineering': {'status': 'passed_on_behavior_snapshot', 'unit_tests': state['unit_tests_passed'],
            'candidate_commit': behavior_commit, 'transfer_to_package_or_CI': False},
        'first_pass': {'status': 'passed_non_regression', **metrics, 'attempt_denominator': len(lock),
            'original_denominator': metrics['scorable'], 'v1_absolute_development_check': 'passed' if first_pass_pass else 'failed',
            'scope': 'original_development_not_formal_whole_cohort'},
        'followup': {'status': 'passed_tool_reachability', 'scope': followup['scope'],
            'arms': followup['arms'], 'coverage_review': 'pending_independent_review',
            'noise': followup['followup_noise'], 'merged_into_first_pass': False},
        'costs': {'final_fixed20': final_cost, 'all_R2_attempts': {k:v for k,v in costs.items() if k not in ('snapshots', 'followup_arms')},
            'installed_probe': engineering.get('probe_cost'),
            'unmeasured': ['complete_disk_IO_for_index_hash_validation', 'independent_operator_effectiveness']},
        'completed_independent_reviews': {'five_context_files': {'status': 'completed', 'reviewer': receipt['reviewer'],
            'classifications': context['context_classifications'], 'reused_without_new_review': True},
            'issue_62746': {'status': 'completed_applicable_historical_miss', 'reviewer': validation['reviewer'],
                'rows': validation['rows'], 'denominator': 1, 'merged_into_original9': False}},
        'parallel_independent_tasks': work['pending'], 'historical_formal_reports': historical,
        'formal_quality': {'status': 'blocked', 'current_candidate_whole_cohort_metrics': None,
            'thresholds': refs['thresholds'], 'required_conditions': data['thresholds'],
            'failures': [] if first_pass_pass else ['original_development_complete_hits_below_0.8'],
            'pending': ['current_candidate_independent_quality_proof', 'six_domain_coverage',
                        'useful_uncovered_clues', 'independent_investigation_effectiveness', 'strict_BE_difference_review'],
            'actual_version_quality_gate': validate_quality(root, root/'release/team-trial-plan.yaml'),
            'version_gate_note': '0.17 not_applicable is not a 0.18 quality pass'},
        'release': {'formal_0_18_0': 'blocked', 'experimental_0_18_0rc1': 'not_configured',
            'internal_use': 'engineering_verified' if engineering['status'] == 'passed' else 'package_verification_pending',
            'approvals': {'pilot_operator': 'not_requested', 'release_owner': 'not_requested'},
            'CI': 'not_executed', 'decision': 'internal_only_no_release', 'release_ready': False},
        'new_Doris_predictions': 0, 'new_behavior_candidates': 0, 'private_labels_read': False,
        'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False}
    reader.verify()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True); p.add_argument('--inputs', required=True, help='path=SHA256')
    p.add_argument('--candidate-commit', required=True); p.add_argument('--engineering', help='path=SHA256')
    p.add_argument('--output', type=Path, required=True); args = p.parse_args()
    def ref(value):
        path, digest = value.rsplit('=', 1); return {'path': path, 'sha256': digest}
    result = summarize(args.root, ref(args.inputs), args.candidate_commit,
                       engineering_ref=ref(args.engineering) if args.engineering else None)
    with args.output.open('x') as f:json.dump(result, f, ensure_ascii=False, indent=2);f.write('\n')
    print(json.dumps({'status': result['release']['decision'], 'first_pass': result['first_pass']['complete_hits'],
                      'engineering': result['engineering']['status']}))


if __name__ == '__main__':
    main()
