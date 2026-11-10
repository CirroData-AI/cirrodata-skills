"""Clean, label-free replay of frozen investigation inputs on exact Git trees.

This operator exports predictions, not quality approval. Existing source and
coverage labels must be consumed separately, after all predictions are frozen.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args]).decode().strip()


def clean(path, expected):
    if git(path, 'rev-parse', 'HEAD') != expected or git(path, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('exact clean committed checkout required: ' + str(path))


def implementation(root):
    return {str(path.relative_to(root)): sha(path) for directory in ('cirrodata_skills', 'scripts', 'tests')
            for path in sorted((root / directory).glob('*.py'))}
implementation_binding = implementation(Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills'))
def development_control(path, expected):
    if git(path, 'rev-parse', 'HEAD') != expected or implementation(path) != implementation_binding:
        raise ValueError('development implementation changed during replay')
    if not git(path, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('this operator is explicitly dirty-control development')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', action='append', default=[], help='Exact commit=read-only checkout')
    parser.add_argument('--index', action='append', default=[], help='Exact commit=bound index')
    args = parser.parse_args()
    control, output = args.control.resolve(), args.output.resolve()
    if output.is_relative_to(control):
        raise ValueError('caller-owned output must be outside the clean control checkout')
    development_control(control, args.commit)
    repositories = {key: Path(value).resolve() for key, value in (r.split('=', 1) for r in args.repo)}
    indexes = {key: Path(value).resolve() for key, value in (r.split('=', 1) for r in args.index)}
    for commit, repo in repositories.items():
        clean(repo, commit)
    sys.path.insert(0, str(control))
    os.environ['CIRRODATA_SKILLS_ROOT'] = str(control)
    import yaml
    from cirrodata_skills.localization_investigation import investigate_run
    from cirrodata_skills.qualification import validate_document
    from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
    from cirrodata_skills.index_binding import validate_index
    cases = []
    for name, cohort in (('global-investigation-v1', 'original'), ('global-investigation-v2', 'source_extension')):
        base = control / 'evaluation' / name
        lock = json.loads((base / 'input-lock.json').read_bytes())
        cases.extend({**row, 'input_path': base / row['input'], 'cohort': cohort} for row in lock['cases'])
    packet = control / 'evaluation/global-investigation-labels-v4'
    registry = json.loads((packet / 'extension-inventory-v1.json').read_bytes())
    cases.extend({**row, 'input_path': packet / row['input']['path'],
                  'sha256': row['input']['sha256'], 'cohort': 'historical_extension'} for row in registry['cases'])
    if len(cases) != 20 or len({row['case_id'] for row in cases}) != 20:
        raise ValueError('frozen twenty-attempt cohort drift')
    for row in cases:
        if sha(row['input_path']) != row['sha256']:
            raise ValueError('frozen input drift: ' + row['case_id'])
        baseline = row['baseline_commit']
        validate_index(repositories[baseline], indexes[baseline], baseline)
    output.mkdir(parents=True, exist_ok=False)
    reports = output / 'reports'
    reports.mkdir()
    workspace = output / 'workspace'
    results = []
    for row in cases:
        cid, baseline = row['case_id'], row['baseline_commit']
        target = workspace / 'inputs' / cid / row['input_path'].name
        target.parent.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(row['input_path'], target)
        payload = yaml.safe_load(target.read_bytes())
        contract = create_contract(workspace_value=str(workspace), run_id=cid,
            repo_value=str(repositories[baseline]), base_ref=baseline, query=payload['description'],
            evidence_values=[str(target)], control_root_value=str(control))
        report = investigate_run(workspace, cid, relation_index=indexes[baseline], control_root=control)
        report_path = reports / (cid + '.report.json')
        atomic_write(report_path, report)
        validate_document(control, report_path, 'localization-investigation-v2.schema.json')
        if (report['allowed_files'] or report['allowed_test_files'] or report['required_tests']
                or report['automatic_mutation_authorized'] is not False):
            raise ValueError('read-only authority drift')
        limits = {'max_files': 11, 'max_inspected_files': 64, 'max_blob_bytes': 65536, 'max_source_bytes': 262144}
        if any(report['budget'][key] != value for key, value in limits.items()):
            raise ValueError('initial retrieval budget drift')
        if report['budget']['inspected_bytes'] > 262144 or report['budget']['total_search_probes'] > 12:
            raise ValueError('physical read/search accounting drift')
        results.append({'case_id': cid, 'cohort': row['cohort'], 'baseline_commit': baseline,
            'input_sha256': row['sha256'], 'contract_sha256': sha(Path(contract)),
            'report_sha256': sha(report_path), 'status': report['status'],
            'paths': [f['path'] for f in report['files']], 'control_commit': args.commit})
        print(cid, 'READ_ONLY_REPORT_FROZEN', flush=True)
    # Compare only after every prediction was frozen. No evaluator labels or
    # historical patch were read by the predictor or used for file selection.
    comparison = []
    for row in results:
        cid = row['case_id']
        prior = control / 'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/investigation/reports' / (cid + '.report.json')
        old = json.loads(prior.read_bytes())
        if old['baseline_commit'] != row['baseline_commit']:
            raise ValueError('comparison baseline drift')
        old_paths = {f['path'] for f in old['files']}
        comparison.append({'case_id': cid, 'prior_report_sha256': sha(prior),
            'current_report_sha256': row['report_sha256'],
            'added_paths': sorted(set(row['paths']) - old_paths),
            'removed_paths': sorted(old_paths - set(row['paths'])),
            'classification': 'path_difference_not_quality_or_non_regression_approval'})
    for commit, repo in repositories.items():
        clean(repo, commit)
    development_control(control, args.commit)
    atomic_write(output / 'summary.json', {'control_commit': args.commit, 'control_clean_before_and_after': False, 'control_dirty_expected': True, 'implementation_sha256': implementation_binding,
        'mode': 'dirty_control_development_not_formal_acceptance', 'cases': results,
        'old_predictions_overwritten': False, 'labels_consumed_by_predictor': False,
        'human_approvals_added': 0, 'quality_metrics_calculated': False,
        'required_tests': [], 'allowed_files': [], 'runtime_executed': False,
        'new_held_out_claim': False, 'release_ready': False})
    atomic_write(output / 'comparison.json', {'cases': comparison, 'quality_metrics_calculated': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    atomic_write(output / 'inventory.json', {'format': 'retrieval-replay-inventory/v1', 'files': members})
    print('FROZEN', sha(output / 'inventory.json'), flush=True)


if __name__ == '__main__':
    main()
