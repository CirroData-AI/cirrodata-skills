"""Freeze semantic assets and dirty-source development replay; never acceptance."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import yaml

from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
from cirrodata_skills.qualification import validate_document

ROOT = Path(__file__).resolve().parents[2]
FROZEN = '3e39b40ec3c37d869ace945588f36f5889685ed4'
BASELINE = '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
SOURCES = ('cirrodata_skills/business_navigation.py', 'cirrodata_skills/localization_investigation.py',
    'cirrodata_skills/sql_problem_features.py', 'cirrodata_skills/semantic_retrieval.py',
    'cirrodata_skills/relation_index.py', 'knowledge-map/investigation-semantics.yaml',
    'schemas/investigation-semantics.schema.json', 'evaluation/operators/replay_v018_business_development.py')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(output, old_control, mappings):
    output.mkdir(parents=True, exist_ok=False)
    def git(path, *args):
        return subprocess.check_output(['git', '-C', str(path), *args]).decode().strip()
    assert git(old_control, 'rev-parse', 'HEAD') == FROZEN and not git(old_control, 'status', '--porcelain')
    for commit, (repo, _) in mappings.items():
        assert git(repo, 'rev-parse', 'HEAD') == commit and not git(repo, 'status', '--porcelain')
    snapshots = {p: sha(ROOT / p) for p in SOURCES}
    for relative in SOURCES:
        target = output / 'source-snapshot' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    assets = ROOT / 'evaluation/global-investigation-v3'
    lock_path = assets / 'input-lock.json'
    if not lock_path.exists():
        cases = [{'case_id': p.stem, 'input': str(p.relative_to(assets)), 'sha256': sha(p),
            'size_bytes': p.stat().st_size, 'baseline_commit': BASELINE,
            'classification': 'development_semantic_scenario', 'real_defect_claim': False,
            'eligible_for_original_real_case_gate': False, 'independent_coverage_approved': False}
            for p in sorted((assets / 'inputs').glob('*.yaml'))]
        with lock_path.open('x') as handle:
            handle.write(json.dumps({'format': 'source-only-semantic-asset-extension/v1',
                'control_baseline': FROZEN, 'parent_input_lock_sha256': sha(ROOT / 'evaluation/global-investigation-v2/input-lock.json'),
                'old_seventeen_attempts_preserved': True, 'cases': cases, 'labels_in_prediction_inputs': False,
                'held_out_claim': False, 'runtime_executed': False, 'execution_authorized': False}, indent=2) + '\n')
    lock = json.loads(lock_path.read_bytes())
    atomic_write(output / 'asset-input-lock.json', lock)
    workspace = output / 'workspace'
    env = {k: v for k, v in os.environ.items() if k not in ('RUN_ID', 'RUN_MANIFEST', 'RUN_DIR', 'CIRRODATA_WORKSPACE')}
    env.update(PYTHONPATH=str(old_control), CIRRODATA_SKILLS_ROOT=str(old_control), PYTHONDONTWRITEBYTECODE='1')
    # New assets receive a real clean pre-change first prediction before any
    # current-source prediction or label construction for these assets.
    for case in lock['cases']:
        source = assets / case['input']
        assert sha(source) == case['sha256']
        target = workspace / 'inputs' / case['case_id'] / 'input.yaml'
        target.parent.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(source, target)
        repo, index = mappings[case['baseline_commit']]
        create_contract(workspace_value=str(workspace), run_id=case['case_id'], repo_value=str(repo),
            base_ref=case['baseline_commit'], query=yaml.safe_load(source.read_bytes())['description'],
            evidence_values=[str(target)], control_root_value=str(old_control))
        baseline_path = output / 'asset-first' / (case['case_id'] + '.json')
        baseline_path.parent.mkdir(exist_ok=True)
        with baseline_path.open('xb') as handle:
            result = subprocess.run([sys.executable, '-B', '-m', 'cirrodata_skills.cli', 'replay', 'investigate-v2',
                '--workspace', str(workspace), '--run-id', case['case_id'], '--index-dir', str(index)],
                cwd=old_control, env=env, stdout=handle, stderr=subprocess.PIPE)
        if result.returncode:
            raise RuntimeError('preserved failed asset prediction: ' + result.stderr.decode())
        print('new asset frozen first prediction', case['case_id'], flush=True)
    rows = []
    for name in ('global-investigation-v1', 'global-investigation-v2', 'global-investigation-v3'):
        base = ROOT / 'evaluation' / name
        cases = json.loads((base / 'input-lock.json').read_bytes())['cases']
        for case in cases:
            cid = case['case_id']
            source = base / case['input']
            assert sha(source) == case['sha256']
            repo, index = mappings[case['baseline_commit']]
            run_id = cid if name != 'global-investigation-v3' else cid + '-current'
            if name == 'global-investigation-v3':
                target = workspace / 'inputs' / run_id / 'input.yaml'
                target.parent.mkdir(parents=True, exist_ok=False)
                shutil.copyfile(source, target)
                create_contract(workspace_value=str(workspace), run_id=run_id, repo_value=str(repo),
                    base_ref=case['baseline_commit'], query=yaml.safe_load(source.read_bytes())['description'],
                    evidence_values=[str(target)], control_root_value=str(ROOT))
            if name != 'global-investigation-v3':
                target = workspace / 'inputs' / cid / 'input.yaml'
                target.parent.mkdir(parents=True, exist_ok=False)
                shutil.copyfile(source, target)
                create_contract(workspace_value=str(workspace), run_id=cid, repo_value=str(repo),
                    base_ref=case['baseline_commit'], query=yaml.safe_load(source.read_bytes())['description'],
                    evidence_values=[str(target)], control_root_value=str(ROOT))
            report = investigate_run(workspace, run_id, relation_index=index, control_root=ROOT)
            new_path = output / 'reports' / (cid + '.json')
            atomic_write(new_path, report)
            validate_document(ROOT, new_path, 'localization-investigation-v2.schema.json')
            prior = (output / 'asset-first' / (cid + '.json') if name == 'global-investigation-v3' else
                ROOT / 'evaluation/evidence/0.18.0/clean-3e39b40-v1/investigation' / (cid + '.report.json'))
            old = json.loads(prior.read_bytes())
            for key in ('max_files', 'max_terms', 'max_inspected_files', 'max_blob_bytes', 'max_source_bytes'):
                assert old['budget'][key] == report['budget'][key]
            assert not report['allowed_files'] and not report['allowed_test_files'] and not report['required_tests']
            rows.append({'case_id': cid, 'baseline_commit': case['baseline_commit'], 'input_sha256': case['sha256'],
                'status': report['status'], 'old_report_sha256': sha(prior), 'new_report_sha256': sha(new_path),
                'old_paths': [r['path'] for r in old['files']], 'new_paths': [r['path'] for r in report['files']],
                'initial_source_budgets_equal': True, 'permissions_empty': True,
                'asset_kind': 'existing_regression_semantic_scenario' if name == 'global-investigation-v3' else 'preserved_development_case'})
            print(cid, report['status'], len(report['files']), flush=True)
    assert snapshots == {p: sha(ROOT / p) for p in SOURCES}
    assert git(old_control, 'rev-parse', 'HEAD') == FROZEN and not git(old_control, 'status', '--porcelain')
    for commit, (repo, _) in mappings.items():
        assert git(repo, 'rev-parse', 'HEAD') == commit and not git(repo, 'status', '--porcelain')
    atomic_write(output / 'summary.json', {'status': 'dirty_control_development_replay_not_formal_acceptance',
        'source_snapshot_sha256': snapshots, 'comparison_control_commit': FROZEN, 'cases': rows,
        'old_seventeen_preserved': True, 'new_semantic_assets': 2, 'new_assets_counted_as_real_defects': False,
        'source_worktrees_unchanged': True, 'labels_consumed_by_prediction': False,
        'quality_metrics_calculated': False, 'runtime_executed': False, 'held_out_claim': False,
        'automatic_mutation_authorized': False})
    atomic_write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--old-control', type=Path, required=True)
    parser.add_argument('--source-index', action='append', required=True)
    args = parser.parse_args()
    mappings = {c: (Path(r), Path(i)) for c, r, i in (v.split('=', 2) for v in args.source_index)}
    run(args.output.resolve(), args.old_control.resolve(), mappings)
