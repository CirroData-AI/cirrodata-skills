"""Local human trial launcher; records real CLI use, never supplies an assessment."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import zipfile


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def load(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError('bounded regular JSON file required')
    return json.loads(path.read_bytes())


def save(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def utc(value):
    if not isinstance(value, str):
        raise ValueError('explicit UTC timestamp required')
    parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.utcoffset() != dt.timedelta(0):
        raise ValueError('explicit UTC timestamp required')
    return parsed


def operator_record(value):
    if (set(value) != {'name', 'source', 'participated_in_rule_changes',
            'participated_in_case_localization', 'materials_already_seen', 'declared_at_utc'}
            or not isinstance(value['name'], str) or not value['name'].strip()
            or value['name'] in ('Codex', 'template')
            or value['source'] != 'explicit_human_response'
            or value['participated_in_rule_changes'] is not False
            or value['participated_in_case_localization'] is not False
            or not isinstance(value['materials_already_seen'], list)
            or any(not isinstance(x, str) or not x.strip() for x in value['materials_already_seen'])):
        raise ValueError('actual independent operator declaration required; blank template is not evidence')
    utc(value['declared_at_utc'])
    return value


def packet(path):
    path = Path(path).resolve()
    value = load(path / 'packet.json')
    for name, digest in value['files_sha256'].items():
        file = path / name
        if (file.is_symlink() or not file.resolve().is_relative_to(path)
                or sha(file) != digest):
            raise ValueError('trial packet content drift')
    return path, value


def session(path):
    directory = Path(path).resolve()
    value = load(directory / 'session.json')
    root, binding = packet(value['packet'])
    if sha(root / 'packet.json') != value['packet_sha256']:
        raise ValueError('trial packet binding drift')
    if (value['case_id'] not in {r['case_id'] for r in binding['tasks']}
            or value['candidate_commit'] != binding['candidate_commit']
            or Path(value['workspace']).resolve() != directory / 'workspace'
            or not Path(value['source_report']).resolve().is_relative_to(directory / 'workspace')):
        raise ValueError('trial session path/candidate drift')
    operator_record(load(directory / 'operator.json'))
    if sha(directory / 'operator.json') != value['operator_sha256']:
        raise ValueError('operator declaration drift')
    if value.get('attempt_registry'):
        if Path(value['attempt_registry']) != root / '.attempts' / (value['case_id'] + '.json'):
            raise ValueError('attempt registry path drift')
        registered = load(value['attempt_registry'])
        if registered != {'session': str(directory), 'case_id': value['case_id'],
                           'packet_sha256': value['packet_sha256'], 'operator_sha256': value['operator_sha256']}:
            raise ValueError('case attempt registry drift')
    if sha(root / binding['wheel']) != binding['wheel_sha256']:
        raise ValueError('wheel binding drift')
    previous = None
    for number, record in enumerate(sorted((directory / 'commands').glob('[0-9][0-9][0-9][0-9].json')), 1):
        item = load(record)
        if item['sequence'] != number or item['parent_sha256'] != previous:
            raise ValueError('trial command history drift')
        for key in ('stdout', 'stderr'):
            relative = Path(item[key]['path'])
            file = directory / relative
            if (relative.is_absolute() or '..' in relative.parts or file.is_symlink()
                    or not file.resolve().is_relative_to(directory / 'commands')):
                raise ValueError('trial output path escape')
            if sha(file) != item[key]['sha256']:
                raise ValueError('trial output history drift')
        previous = sha(record)
    if value.get('source_sha256') and sha(Path(value['source_report'])) != value['source_sha256']:
        raise ValueError('trial initial report drift')
    return directory, value, root, binding


def command(directory, argv, *, env, operation, parse_json=True):
    """Every failure is retained, including a failed physical read."""
    commands = directory / 'commands'
    if commands.is_symlink():
        raise ValueError('trial command directory cannot be a symlink')
    commands.mkdir(exist_ok=True)
    old = sorted(commands.glob('[0-9][0-9][0-9][0-9].json'))
    number = len(old) + 1
    prefix = commands / f'{number:04d}'
    start = time.monotonic()
    result = subprocess.run(argv, cwd=directory, env=env, capture_output=True)
    stdout = prefix.with_suffix('.stdout'); stderr = prefix.with_suffix('.stderr')
    stdout.write_bytes(result.stdout); stderr.write_bytes(result.stderr)
    save(prefix.with_suffix('.json'), {'sequence': number,
        'parent_sha256': sha(old[-1]) if old else None, 'operation': operation,
        'command': argv, 'cwd': str(directory), 'returncode': result.returncode,
        'elapsed_seconds': time.monotonic() - start,
        'finished_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'stdout': {'path': str(stdout.relative_to(directory)), 'sha256': sha(stdout)},
        'stderr': {'path': str(stderr.relative_to(directory)), 'sha256': sha(stderr)}})
    if result.returncode:
        raise ValueError(f'{operation} failed ({result.returncode}); complete output retained in {prefix}')
    return json.loads(result.stdout) if parse_json and result.stdout.strip() else None


def verify_task(row):
    def git(*args):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', row['repo'], *args],
                                       text=True).strip()
    binding = row['index_binding']; index = Path(row['index'])
    if (git('rev-parse', 'HEAD') != row['baseline']
            or git('rev-parse', 'HEAD^{tree}') != binding['tree_sha']
            or git('status', '--porcelain=v1', '--untracked-files=normal')
            or load(index / 'summary.json')['repository_binding'] != binding):
        raise ValueError('trial source/index binding drift')
    for name, digest in binding['index_files_sha256'].items():
        file = index / name
        if file.is_symlink() or not file.resolve().is_relative_to(index.resolve()) or sha(file) != digest:
            raise ValueError('trial index bytes drift')


def installed_bytes(directory, wheel):
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.endswith('/') or name.endswith('.dist-info/RECORD'):
                continue  # pip legitimately adds its generated entry point to RECORD.
            relative = name
            if '.data/' in name:
                kind, relative = name.split('.data/', 1)[1].split('/', 1)
                if kind not in ('data', 'purelib', 'platlib'):
                    raise ValueError('unsupported wheel installation scheme: ' + kind)
            file = directory / 'target' / relative
            if file.is_symlink() or not file.is_file() or hashlib.sha256(archive.read(name)).hexdigest() != sha(file):
                raise ValueError('installed wheel byte drift: ' + name)


def environment(directory):
    env = os.environ.copy()
    for key in ('CIRRODATA_SKILLS_ROOT', 'CIRRODATA_WORKSPACE', 'RUN_ID', 'RUN_DIR', 'RUN_MANIFEST'):
        env.pop(key, None)
    env.update(PYTHONPATH=str(directory / 'target'), PYTHONDONTWRITEBYTECODE='1',
               PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1')
    return env


def start(packet_path, case_id, operator_path, output):
    root, binding = packet(packet_path)
    rows = [r for r in binding['tasks'] if r['case_id'] == case_id]
    if len(rows) != 1:
        raise ValueError('exact fixed trial case required')
    row = rows[0]
    if not re.fullmatch(r'[\w.-]{1,128}', case_id):
        raise ValueError('safe fixed case ID required')
    operator = operator_record(load(operator_path))
    verify_task(row)
    attempts = root / '.attempts'
    if attempts.is_symlink():
        raise ValueError('attempt registry cannot be a symlink')
    attempts.mkdir(exist_ok=True)
    registered = attempts / (case_id + '.json')
    if registered.exists():
        raise ValueError('case already started; retain or resume its original session, never reset its budget')
    directory = Path(output).resolve(); directory.mkdir()  # Never replace an old attempt.
    env = environment(directory)
    save(directory / 'operator.json', operator)
    cli = [str(directory / 'target/bin/cirrodata-skills')]
    workspace = directory / 'workspace'
    target = workspace / 'inputs' / case_id / Path(row['input']).name
    target.parent.mkdir(parents=True); target.write_bytes((root / row['input']).read_bytes())
    source = target.parent / 'source-report.json'
    value = {'format': 'independent-local-trial-session/v1', 'packet': str(root),
        'packet_sha256': sha(root / 'packet.json'), 'case_id': case_id,
        'candidate_commit': binding['candidate_commit'], 'wheel_sha256': binding['wheel_sha256'],
        'operator_sha256': sha(directory / 'operator.json'), 'workspace': str(workspace),
        'source_report': str(source), 'attempt_registry': str(registered)}
    save(registered, {'session': str(directory), 'case_id': case_id,
        'packet_sha256': value['packet_sha256'], 'operator_sha256': value['operator_sha256']})
    save(directory / 'session.json', value)
    command(directory, [sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps',
            '--target', str(directory / 'target'), str(root / binding['wheel'])], env=env,
            operation='install', parse_json=False)
    installed_bytes(directory, root / binding['wheel'])
    installed = command(directory, cli + ['root', '--json'], env=env, operation='installed-root')
    if not Path(installed['root']).resolve().is_relative_to(directory / 'target'):
        raise ValueError('CLI escaped installed package')
    # Bootstrap intentionally returns text; record it without inferring a verdict.
    command(directory, cli + ['bootstrap', '--workspace', str(workspace), '--run-id', case_id,
        '--repo', row['repo'], '--base-ref', row['baseline'], '--query', row['query'],
        '--evidence', str(target)], env=env, operation='bootstrap', parse_json=False)
    report = command(directory, cli + ['replay', 'investigate-v2', '--workspace', str(workspace),
        '--run-id', case_id, '--index-dir', row['index']], env=env, operation='initial-investigation')
    if (any(report['budget'][k] != v for k, v in binding['first_pass_limits'].items())
            or report['baseline_commit'] != row['baseline'] or report['run_id'] != case_id
            or any(report[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized'))):
        raise ValueError('initial trial budget drift')
    save(source, report)
    # Completion is separate: a failed launch never acquires a usable source hash.
    save(directory / 'initial-binding.json', {'source_sha256': sha(source),
        'index_binding': row['index_binding'], 'candidate_commit': binding['candidate_commit']})
    return {'session': str(directory), 'status': 'awaiting_independent_use', 'source_sha256': sha(source)}


def invoke(directory, operation, request=None, proposal_id=None, parent=None):
    directory, value, root, binding = session(directory)
    installed_bytes(directory, root / binding['wheel'])
    initial = load(directory / 'initial-binding.json')
    if sha(Path(value['source_report'])) != initial['source_sha256']:
        raise ValueError('initial report binding drift')
    if (directory / 'export.json').exists():
        raise ValueError('trial already exported; preserve its history')
    mapping = {'status': 'investigation-status', 'fragment-status': 'fragment-status',
               'prepare': 'investigation-proposal', 'action': 'investigation-action', 'read': 'inspect-fragments'}
    if operation not in mapping:
        raise ValueError('only existing read-only investigation operations allowed')
    records = [load(p) for p in sorted((directory / 'commands').glob('[0-9][0-9][0-9][0-9].json'))]
    if operation == 'read' and sum(r['operation'] == 'read' for r in records) >= binding['fragment_attempts_max']:
        raise ValueError('fixed trial attempt cap exhausted, including failed attempts')
    if operation == 'read' and records and (dt.datetime.now(dt.timezone.utc) -
            utc(records[0]['finished_utc'])).total_seconds() > binding['human_minutes_stop_per_case'] * 60:
        raise ValueError('trial time cap reached; preserve and export insufficient/blocked evidence')
    argv = [str(directory / 'target/bin/cirrodata-skills'), 'replay', mapping[operation],
            '--workspace', value['workspace'], '--run-id', value['case_id']]
    if operation in ('status', 'prepare'):
        argv += ['--source-report', value['source_report'], '--source-sha256', initial['source_sha256']]
    if operation == 'prepare':
        if not isinstance(proposal_id, str) or not re.fullmatch('[a-f0-9]{64}', proposal_id):
            raise ValueError('select a real generated proposal ID')
        argv += ['--proposal-id', proposal_id]
    if operation in ('action', 'read'):
        request = Path(request).resolve() if request else None
        input_root = Path(value['source_report']).parent
        if request is None or not request.is_relative_to(input_root) or not request.is_file():
            raise ValueError('actual caller request must be inside this trial input root')
        # Keep the submitted bytes as well as the product journal's hash references.
        request_raw = request.read_bytes()
        snapshot = directory / 'commands' / f'request-{sha(request)}.json'
        if not snapshot.exists():
            snapshot.write_bytes(request_raw)
        argv += ['--request', str(request)]
    if parent:
        if not re.fullmatch('[a-f0-9]{64}', parent):
            raise ValueError('exact current parent hash required')
        argv += ['--parent-sha256', parent]
    return command(directory, argv, env=environment(directory), operation=operation)


def export(directory, reflection_path):
    directory, value, root, binding = session(directory)
    reflection = load(reflection_path)
    if (set(reflection) != {'operator', 'conclusion', 'supported', 'counterevidence',
            'competing_explanations', 'stop_reason', 'human_minutes', 'manual_interventions',
            'usefulness', 'finished_at_utc'}
            or reflection['operator'] != load(directory / 'operator.json')['name']
            or reflection['conclusion'] not in ('supported', 'insufficient', 'baseline_not_applicable', 'blocked')
            or reflection['usefulness'] not in ('useful', 'not_useful', 'inconclusive')
            or type(reflection['human_minutes']) not in (int, float) or not 0 <= reflection['human_minutes'] <= 480
            or not isinstance(reflection['manual_interventions'], list)
            or any(not isinstance(reflection[k], str) or not reflection[k].strip()
                   for k in ('supported', 'counterevidence', 'competing_explanations', 'stop_reason'))):
        raise ValueError('actual independent reflection, unknowns, stop and costs required')
    utc(reflection['finished_at_utc'])
    status = invoke(directory, 'status')
    if status['pending'] is not None:
        raise ValueError('resolve or terminate the pending action before exporting')
    records = [load(p) for p in sorted((directory / 'commands').glob('[0-9][0-9][0-9][0-9].json'))]
    fragments = status['fragment_resume']
    initial = load(value['source_report'])
    returned = sum(len(f['text'].encode()) for p in
        (Path(value['workspace']) / 'runs' / value['case_id'] / 'investigation-v2').glob('[0-9][0-9][0-9][0-9].json')
        for f in load(p)['fragments'])
    result = {'format': 'independent-local-use-result/v1', 'candidate_commit': binding['candidate_commit'],
        'case_id': value['case_id'], 'operator_declaration': load(directory / 'operator.json'),
        'reflection': reflection, 'source_report_sha256': sha(value['source_report']),
        'packet_sha256': value['packet_sha256'], 'wheel_sha256': binding['wheel_sha256'],
        'commands': records, 'final_status': status,
        'costs': {'initial_git_bytes': initial['budget']['inspected_bytes'],
            'initial_index_metadata_bytes': initial['budget']['native_companions']['shared_metadata_bytes'],
            'fragment_git_bytes': fragments['charged_read_bytes'],
            'fragment_cache_bytes': fragments['charged_cache_read_bytes'],
            'fragment_unreported_read_bytes': fragments['unreported_read_bytes'],
            'returned_excerpt_bytes': returned,
            'fragment_attempts_including_failed': sum(r['operation'] == 'read' for r in records),
            'cli_stdout_bytes': sum((directory / r['stdout']['path']).stat().st_size for r in records),
            'human_minutes': reflection['human_minutes'],
            'unmeasured': ['full binding/hash verification filesystem IO', 'unreported human activity']},
        'identity_basis': 'explicit human declaration, not cryptographic identity verification',
        'human_stop_limit_exceeded': reflection['human_minutes'] > binding['human_minutes_stop_per_case'],
        'first_pass_backfilled': False, 'runtime_Doris': False,
        'formal_quality_approved': False, 'release_ready': False}
    save(directory / 'reflection.json', reflection)
    save(directory / 'export.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    p = subs.add_parser('start'); p.add_argument('--packet', type=Path, required=True)
    p.add_argument('--case', required=True); p.add_argument('--operator', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = subs.add_parser('invoke'); p.add_argument('--session', type=Path, required=True)
    p.add_argument('--operation', choices=['status', 'fragment-status', 'prepare', 'action', 'read'], required=True)
    p.add_argument('--request', type=Path); p.add_argument('--proposal-id'); p.add_argument('--parent-sha256')
    p = subs.add_parser('export'); p.add_argument('--session', type=Path, required=True)
    p.add_argument('--reflection', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'start':
        result = start(args.packet, args.case, args.operator, args.output)
    elif args.command == 'invoke':
        result = invoke(args.session, args.operation, args.request, args.proposal_id, args.parent_sha256)
    else:
        result = export(args.session, args.reflection)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
