"""Seal a completed clean engineering replay, including any blocked quality result."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from evaluation.operators.archive_v018_business_development import verify_inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def archive(source, output, expected):
    control = source / 'control'
    if subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() != expected:
        raise ValueError('exact clean control required')
    if subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all']):
        raise ValueError('control changed during replay')
    for phase in ('investigation', 'recovery', 'non-regression'):
        receipt = read(source / (phase + '-orchestration.json'))
        if receipt['control_commit'] != expected or not receipt['control_worktree_clean']:
            raise ValueError('phase control drift')
        for row in receipt['entries']:
            if (row['returncode'] or sha(source / row['generated']) != row['generated_sha256']
                    or sha(source / row['log']) != row['log_sha256']):
                raise ValueError('phase failed or changed')
        verify_inventory(source / phase / 'evidence')
    verify_inventory(source / 'semantic-assets/evidence')
    verify_inventory(source / 'quality')
    tests = (source / 'engineering-tests.log').read_text()
    match = re.search(r'^Ran (\d+) tests in [\d.]+s$', tests, re.M)
    if not match or not re.search(r'^OK$', tests, re.M):
        raise ValueError('passing complete engineering tests required')
    engineering = read(source / 'engineering-adapter.json')
    if engineering['control_commit'] != expected or any(r['returncode'] for r in engineering['commands']):
        raise ValueError('engineering gate failed')
    for row in engineering['commands']:
        if sha(source / row['log']) != row['sha256']:
            raise ValueError('engineering log drift')
    comparison = read(source / 'investigation/evidence/comparison.json')
    if comparison['control_commit'] != expected or len(comparison['cases']) != 17:
        raise ValueError('original investigation denominator changed')
    for row in comparison['cases']:
        if not all(row[k] for k in ('frozen_input_equal', 'query_equal', 'baseline_equal',
                                   'initial_budget_limits_equal', 'permissions_empty')):
            raise ValueError('investigation identity or permission regression')
    recovery = read(source / 'recovery/evidence/summary.json')
    if len(recovery['cases']) != 2 or not all(r['resumed_source_read_bytes'] < r['cold_source_read_bytes']
            and r['identical_request_new_source_read_bytes'] == 0 and r['original_report_preserved']
            for r in recovery['cases']):
        raise ValueError('real recovery acceptance failed')
    drift = read(source / 'recovery/controlled-drift.json')
    if not drift['history_and_read_ledger_unchanged']:
        raise ValueError('controlled input drift changed recovery state')
    semantic = read(source / 'semantic-assets/evidence/summary.json')
    if (semantic['control_commit'] != expected or len(semantic['cases']) != 2
            or not all(r['same_input_query_baseline_source_budgets'] and r['permissions_empty']
                       and not r['eligible_for_original_real_case_gate'] for r in semantic['cases'])):
        raise ValueError('semantic supplement identity or evidence authority drift')
    nonreg = read(source / 'non-regression/evidence/summary.json')
    nine = read(source / 'non-regression/evidence/nine-case-replay.json')
    if nonreg['status'] != 'passed' or nonreg['rows'] != 6 or nine['status'] != 'passed' or len(nine['cases']) != 9:
        raise ValueError('repository non-regression failed')
    quality = read(source / 'quality/quality.json')
    output.mkdir(parents=True, exist_ok=False)
    for phase in ('investigation', 'recovery', 'non-regression', 'semantic-assets'):
        shutil.copytree(source / phase / 'evidence', output / phase)
    for phase in ('investigation', 'semantic-assets'):
        shutil.copytree(source / phase / 'workspace', output / phase / 'workspace')
    for name in ('runs', 'predictions'):
        shutil.copytree(source / 'non-regression/nine-case-workspace' / name,
                        output / 'non-regression/workspace' / name)
    shutil.copytree(source / 'recovery/drift-workspace', output / 'recovery/controlled-drift-workspace')
    shutil.copytree(source / 'quality', output / 'quality')
    orchestration = output / 'orchestration'
    orchestration.mkdir()
    for path in sorted(source.iterdir()):
        if path.is_file():
            shutil.copyfile(path, orchestration / path.name)
    for phase in ('investigation', 'recovery', 'non-regression'):
        for path in sorted((source / phase).iterdir()):
            if path.is_file():
                shutil.copyfile(path, orchestration / (phase + '-' + path.name))
    shutil.copyfile(Path(__file__), orchestration / 'export.py')
    # Digest-address the evaluator's bound source inputs without changing refs.
    material = output / 'quality/bound-material'
    material.mkdir()
    bindings = []
    def collect(value):
        if isinstance(value, dict) and set(value) == {'path', 'sha256'}:
            path = source / value['path']
            if not path.is_file() or sha(path) != value['sha256']:
                raise ValueError('quality bound material drift')
            target = material / value['sha256']
            if not target.exists():
                shutil.copyfile(path, target)
            bindings.append({'original_relative_path': value['path'], 'sha256': value['sha256'],
                'archive_path': str(target.relative_to(output)), 'size_bytes': target.stat().st_size})
        elif isinstance(value, dict):
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)
    for name in ('baseline.json', 'candidate.json', 'provenance.json'):
        collect(read(source / 'quality' / name))
    write(output / 'quality/portable-bindings.json', {'control_commit': expected, 'files': bindings,
        'original_prediction_bytes_unchanged': True, 'requires_accurate_source_for_reconsumption': True})
    write(output / 'acceptance.json', {'control_commit': expected, 'control_worktree_clean': True,
        'comparison_control_commit': comparison['comparison_control_commit'], 'tests': int(match[1]),
        'investigations': 17, 'real_source_recoveries': 2, 'non_regression_cases': 9,
        'controlled_input_drift_rejected_without_state_change': True,
        'cross_branch_checks': 6, 'engineering_acceptance': 'passed',
        'quality_status': quality['status'], 'quality_metrics_calculated': quality['quality_metrics_calculated'],
        'source_labels_verified': quality['structured_labels_verified'],
        'scored_autonomous_cases': quality['scored_autonomous_cases'],
        'scored_assisted_cases': quality['scored_assisted_cases'],
        'quality_pass_not_inferred_from_engineering': True, 'release_ready': False,
        'runtime_executed': False, 'held_out_claim': False, 'automatic_mutation_authorized': False})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'),
            'quality_status': quality['status'], 'release_ready': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected', required=True)
    args = parser.parse_args()
    print(json.dumps(archive(args.source.resolve(), args.output.resolve(), args.expected)))
