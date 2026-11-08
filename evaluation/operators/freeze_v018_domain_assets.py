"""Freeze public historical auth assets and clean two-arm predictions, not held-out."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


BASELINES = {61631: 'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c',
             67345: '4a9956e0a9355407b0388001b1f1d7c70ea22cd0'}
CANDIDATE = 'f86ca922dc8b4ddd70dbc1610f50f7c5e95bc6ba'
COMPARISON = '3e39b40ec3c37d869ace945588f36f5889685ed4'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def check(repo, commit):
    if (subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip() != commit
            or subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--untracked-files=all'])):
        raise ValueError('exact clean source/control required')


def payload(issue):
    number = issue['number']
    if number == 67345:
        match = re.search(r'### How to Reproduce\?\s+```sql\n(.*?)```', issue['body'], re.S)
        if not match:
            raise ValueError('original dictionary reproduction missing')
        description = ('A table and dictionary sharing a name allow a user granted SELECT only on the table '
                       'to see and explain the dictionary. Object authorization should not leak across the two objects.')
        reproduction = {'sql': match.group(1),
            'operation': 'Prerequisites: administrator session and existing database db. Run setup as administrator, then the final USE/SHOW/EXPLAIN as user u.',
            'actual': 'The table-only user can list and explain the same-name dictionary.',
            'expected': 'Reject object-name collisions or independently authorize the dictionary; no table-grant information leak.'}
    else:
        description = ('With ranger-doris, a user denied a plain SELECT can read the same restricted table '
                       'through a CTE self-JOIN. The query must retain column-level authorization checks.')
        # Only public setup and observed SQL, not the body's proposed fix area.
        reproduction = {'sql': '''CREATE DATABASE IF NOT EXISTS test_db;
CREATE TABLE IF NOT EXISTS test_db.restricted_table (id VARCHAR(50), name VARCHAR(100), department VARCHAR(200), salary DECIMAL(10,2)) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES ("replication_num"="1");
INSERT INTO test_db.restricted_table VALUES ('E001','Alice','Engineering',10000),('E002','Bob','Product',12000),('E003','Charlie','Engineering',11000);
CREATE TABLE IF NOT EXISTS test_db.public_table (id VARCHAR(50), info VARCHAR(100)) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES ("replication_num"="1");
INSERT INTO test_db.public_table VALUES ('E001','public info');
CREATE USER IF NOT EXISTS 'test_user'@'%' IDENTIFIED BY 'TestPass123!';
-- Reconnect as test_user after applying the documented Ranger policies.
SELECT * FROM test_db.public_table;
SELECT * FROM test_db.restricted_table LIMIT 1;
SELECT t.id,t.name FROM (WITH base AS (SELECT * FROM internal.test_db.restricted_table) SELECT b1.id,b1.name FROM base b1 LEFT JOIN base b2 ON b1.id=b2.id) AS t LIMIT 3;''',
            'operation': 'FE access_controller_type=ranger-doris; skip_localhost_auth_check=false; Ranger Admin 2.7.0. Configure test_user SELECT on public_table only, no restricted_table privilege; wait for policy synchronization and reconnect as test_user.',
            'actual': 'The direct restricted-table SELECT is denied but the CTE self-JOIN returns restricted rows.',
            'expected': 'Both restricted-table queries must be denied regardless of SQL structure.'}
    return {'schema_version': 'cirrodata.localization-input/v1',
        'case_id': 'historical-auth-' + str(number) + '-v1', 'issue_ref': 'apache/doris#' + str(number),
        'task_type': 'bugfix', 'description': description, 'reproduction': reproduction,
        'source_policy': {'historical_patch_available': False, 'labels_available': False}}


def worker(control, expected, repo, baseline, source, workspace, index, output, build):
    check(control, expected)
    check(repo, baseline)
    sys.path.insert(0, str(control))
    os.environ['CIRRODATA_SKILLS_ROOT'] = str(control)
    from cirrodata_skills.repair_cycle_bootstrap import create_contract
    from cirrodata_skills.localization_investigation import investigate_run
    from scripts.build_repo_index import build_index
    if build:
        build_index(repo, index, 512, False, [], True)
    value = json.loads(source.read_bytes())
    cid = value['case_id']
    target = workspace / 'inputs' / cid / 'input.json'
    target.parent.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source, target)
    create_contract(workspace_value=str(workspace), run_id=cid, repo_value=str(repo),
        base_ref=baseline, query=value['description'], evidence_values=[str(target)], control_root_value=str(control))
    report = investigate_run(workspace, cid, relation_index=index, control_root=control)
    if any(report[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized')):
        raise ValueError('new historical asset cannot authorize repairs')
    write(output, report)
    check(control, expected)
    check(repo, baseline)


def freeze(source_dir, output, candidate_control, comparison_control, repositories):
    check(candidate_control, CANDIDATE)
    check(comparison_control, COMPARISON)
    output.mkdir(parents=True, exist_ok=False)
    for name in ('inputs', 'originals', 'predictions'):
        (output / name).mkdir()
    cases = []
    for number, baseline in BASELINES.items():
        original = source_dir / (str(number) + '.issue.json')
        issue = json.loads(original.read_bytes())
        if issue['number'] != number or issue['html_url'] != 'https://github.com/apache/doris/issues/' + str(number):
            raise ValueError('original issue identity drift')
        shutil.copyfile(original, output / 'originals' / original.name)
        value = payload(issue)
        path = output / 'inputs' / (value['case_id'] + '.json')
        write(path, value)
        cases.append({'case_id': value['case_id'], 'issue': issue['html_url'],
            'input': str(path.relative_to(output)), 'sha256': sha(path), 'size_bytes': path.stat().st_size,
            'baseline_commit': baseline, 'original_issue_sha256': sha(original),
            'classification': 'publicly_analyzed_historical_development_not_held_out',
            'source_paths_and_fix_suggestions_excluded_from_input': True,
            'runtime_reproduction': 'not_checked', 'independent_role_and_coverage_approval': None,
            'eligible_for_quality_gate': False, 'held_out_claim': False})
    write(output / 'input-lock.json', {'format': 'historical-auth-development-extension/v1',
        'recorded_on': '2026-11-08', 'cases': cases, 'original_seventeen_attempts_preserved': True,
        'new_cases_not_automatically_qualified': True, 'original_thresholds_unchanged': True})
    rows = []
    env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
    for case in cases:
        cid, baseline = case['case_id'], case['baseline_commit']
        index = output / ('index-' + baseline[:7])
        results = {}
        for arm, control, expected in [('candidate', candidate_control, CANDIDATE), ('comparison', comparison_control, COMPARISON)]:
            report_path = output / 'predictions' / (cid + '.' + arm + '.json')
            args = [sys.executable, '-B', str(Path(__file__).resolve()), '--worker',
                '--control', str(control), '--expected', expected, '--repo', str(repositories[baseline]),
                '--baseline', baseline, '--source', str(output / case['input']),
                '--workspace', str(output / ('workspace-' + arm)), '--index', str(index), '--report', str(report_path)]
            if arm == 'candidate':
                args.append('--build')
            log = output / (cid + '.' + arm + '.log')
            with log.open('xb') as handle:
                result = subprocess.run(args, cwd=control, env=env, stdout=handle, stderr=subprocess.STDOUT)
            results[arm] = {'control_commit': expected, 'returncode': result.returncode,
                'report_sha256': sha(report_path) if report_path.exists() else None, 'log_sha256': sha(log)}
            if result.returncode:
                raise RuntimeError('preserved failed prediction: ' + str(log))
            print(cid, arm, 'frozen', flush=True)
        rows.append({'case_id': cid, 'baseline_commit': baseline, 'input_sha256': case['sha256'], 'arms': results})
    write(output / 'summary.json', {'format': 'historical-domain-two-arm-freeze/v1', 'cases': rows,
        'counterfactual_old_control_replay_generated_today': True, 'not_original_held_out_predictions': True,
        'labels_constructed_or_consumed_during_prediction': False, 'quality_metrics_calculated': False,
        'runtime_executed': False, 'held_out_claim': False, 'release_ready': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    # Indices are reproducible metadata; preserve their bindings, not millions of rows.
    for baseline in BASELINES.values():
        index = output / ('index-' + baseline[:7])
        shutil.copyfile(index / 'summary.json', output / ('index-binding-' + baseline[:7] + '.json'))
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()
        and not str(p.relative_to(output)).startswith('index-') ]})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true')
    for name in ('control', 'repo', 'source', 'workspace', 'index', 'report', 'source-dir', 'output', 'candidate-control', 'comparison-control'):
        parser.add_argument('--' + name, type=Path)
    for name in ('expected', 'baseline'):
        parser.add_argument('--' + name)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--mapping', action='append', default=[])
    args = parser.parse_args()
    if args.worker:
        worker(args.control, args.expected, args.repo, args.baseline, args.source,
               args.workspace, args.index, args.report, args.build)
    else:
        freeze(args.source_dir.resolve(), args.output.resolve(), args.candidate_control.resolve(),
               args.comparison_control.resolve(), {k: Path(v) for k, v in (item.split('=', 1) for item in args.mapping)})
