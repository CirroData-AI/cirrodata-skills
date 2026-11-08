"""Exact-control counterfactual arms for frozen development extensions, not held-out."""
import argparse
import hashlib
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def clean(repo, expected):
    if (subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip() != expected
            or subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--untracked-files=all'])):
        raise ValueError('exact clean control/source required')


def worker(args):
    clean(args.control, args.expected)
    clean(args.repo, args.baseline)
    sys.path.insert(0, str(args.control))
    os.environ['CIRRODATA_SKILLS_ROOT'] = str(args.control)
    from cirrodata_skills.repair_cycle_bootstrap import create_contract
    from cirrodata_skills.localization_investigation import investigate_run
    value = json.loads(args.source.read_bytes())
    target = args.workspace / 'inputs' / value['case_id'] / 'input.json'
    target.parent.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(args.source, target)
    contract = create_contract(workspace_value=str(args.workspace), run_id=value['case_id'],
        repo_value=str(args.repo), base_ref=args.baseline, query=value['description'],
        evidence_values=[str(target)], control_root_value=str(args.control))
    kwargs = {'control_root': args.control}
    if 'relation_index' in inspect.signature(investigate_run).parameters:
        if args.build:
            from scripts.build_repo_index import build_index
            build_index(args.repo, args.index, 512, False, [], True)
        kwargs['relation_index'] = args.index
    try:
        report = investigate_run(args.workspace, value['case_id'], **kwargs)
        if any(report[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized')):
            raise ValueError('read-only extension unexpectedly grants authority')
        write(args.report, report)
        result = {'outcome': 'report_produced', 'report_sha256': sha(args.report)}
    except Exception as error:
        result = {'outcome': 'blocked', 'error_type': type(error).__name__, 'message': str(error)}
    write(args.report.with_suffix('.result.json'), {**result, 'control_commit': args.expected,
        'control_worktree_clean': True, 'baseline_commit': args.baseline, 'input_sha256': sha(args.source),
        'contract_sha256': sha(contract), 'counterfactual_replay_generated_today': True,
        'labels_consumed': False, 'runtime_executed': False, 'held_out_claim': False})
    clean(args.control, args.expected)
    clean(args.repo, args.baseline)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('control', 'repo', 'source', 'workspace', 'index', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('expected', 'baseline'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    worker(args)
