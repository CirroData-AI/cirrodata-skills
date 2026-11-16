#!/usr/bin/env python3
"""Operator-side evidence collection only. No Doris server startup or automatic cleanup."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import uuid

ROOT = Path(__file__).resolve().parent
SETTINGS = "SET enable_insert_strict = true;\nSET sql_mode = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES';\n"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true', help='Connect and create isolated test objects')
    parser.add_argument('--defaults-extra-file', type=Path, help='Operator-local MySQL client credentials; never copied')
    parser.add_argument('--mysql', default='mysql')
    parser.add_argument('--database', default='repro_62746_' + dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:8])
    parser.add_argument('--out', type=Path)
    parser.add_argument('--timeout', type=int, default=120)
    args = parser.parse_args()
    if not re.fullmatch(r'repro_62746_[a-zA-Z0-9_]+', args.database):
        parser.error('database must start with repro_62746_ and contain only safe identifier characters')
    if args.timeout < 1:
        parser.error('timeout must be positive')
    steps = []
    for path in sorted((ROOT / 'sql').glob('*.sql')):
        text = path.read_text().replace('__DATABASE__', args.database)
        prefix = SETTINGS if path.name.startswith('01_') else f'USE `{args.database}`;\n' + SETTINGS
        steps.append((path.stem, prefix + text, path.name not in {'05_direct_overflow.sql', '08_call.sql'}))
    if not args.execute:
        for name, sql, _ in steps:
            print(f'-- STEP {name}\n{sql}')
        print('-- PREVIEW ONLY: no connection, files or database created.')
        return
    if not args.defaults_extra_file or not args.out:
        parser.error('--execute requires --defaults-extra-file and --out')
    credentials = args.defaults_extra_file.expanduser().resolve()
    if not credentials.is_file():
        parser.error('credential file not found')
    for line in (ROOT / 'SHA256SUMS').read_text().splitlines():
        expected, name = line.split('  ', 1)
        if digest(ROOT / name) != expected:
            parser.error('packet checksum mismatch: ' + name)
    out = args.out.expanduser().resolve()
    if out == ROOT or ROOT in out.parents:
        parser.error('output must be outside packet directory')
    out.mkdir(parents=True, exist_ok=False)
    records = []
    cmd = [args.mysql, '--defaults-extra-file=' + str(credentials), '--protocol=TCP', '--batch', '--raw', '--verbose', '--verbose', '--verbose', '--connect-timeout=15']
    def execute(name, sql):
        (out / (name + '.sql')).write_text(sql)
        start = dt.datetime.now(dt.timezone.utc).isoformat()
        error = None
        with (out / (name + '.stdout.txt')).open('wb') as stdout, (out / (name + '.stderr.txt')).open('wb') as stderr:
            try:
                result = subprocess.run(cmd, input=sql.encode(), stdout=stdout, stderr=stderr, timeout=args.timeout)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code, error = None, 'client_timeout; server statement may still be running'
            except OSError as exc:
                code, error = None, str(exc)
        row = {'step': name, 'started_utc': start, 'finished_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'command_argv': cmd, 'stdin': name + '.sql', 'exit_code': code, 'collector_error': error}
        records.append(row)
        (out / (name + '.execution.json')).write_text(json.dumps(row, indent=2) + '\n')
        return row
    state = 'collection_complete_review_pending'
    try:
        for name, sql in [('00_version', 'SELECT VERSION();\n'), ('00_session', SETTINGS + "SHOW VARIABLES LIKE 'enable_insert_strict';\nSHOW VARIABLES LIKE 'sql_mode';\nSHOW VARIABLES LIKE 'time_zone';\n"), ('00_frontends', 'SHOW FRONTENDS;\n'), ('00_backends', 'SHOW BACKENDS;\n')]:
            execute(name, sql)
        for name, sql, required in steps:
            row = execute(name, sql)
            # A timeout/transport failure must never be classified as the expected overflow error.
            if row['collector_error'] or (required and row['exit_code'] != 0):
                state = 'setup_or_observation_blocked'
                break
    finally:
        summary = {'database': args.database, 'status': state, 'records': records, 'runtime_reproduction_confirmed': False, 'independent_review': 'pending', 'credentials_copied': False, 'cleanup_performed': False, 'packet_sha256sums_sha256': digest(ROOT / 'SHA256SUMS')}
        (out / 'collection-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        for name in ('build-provenance.template.json', 'return-status.template.json'):
            shutil.copyfile(ROOT / name, out / name.replace('.template', ''))
        (out / 'cleanup-MANUAL-ONLY.sql').write_text(f'-- Only after evidence collection and explicit operator decision.\nDROP DATABASE `{args.database}`;\n')
        (out / 'SHA256SUMS.initial').write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(out.iterdir()) if p.is_file() and not p.name.startswith('SHA256SUMS')))
    print(json.dumps({'output': str(out), 'status': state, 'note': 'Fill provenance/status, attach logs, then generate final checksums; no automatic reproduction verdict.'}))

if __name__ == '__main__':
    main()
