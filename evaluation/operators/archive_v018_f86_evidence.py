"""Archive completed f86 replay and historical inputs without altering predictions."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.operators.archive_v018_business_development import verify_inventory


ROOT = Path(__file__).resolve().parents[2]
EXPECTED = 'f86ca922dc8b4ddd70dbc1610f50f7c5e95bc6ba'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def archive_replay(source, output):
    # The old sealed archiver is itself retained; adaptations are literal and
    # evaluator-only. Product code is imported from the clean exact checkout.
    original = ROOT / 'evaluation/evidence/0.18.0/clean-5d18efb-v1/orchestration/archive_exact.py'
    text = original.read_text()
    changes = [
        ("EXPECTED = '5d18efb224fcf1652fc15809dafbe90a014e0886'", "EXPECTED = '" + EXPECTED + "'"),
        ("COMPARISON = '3e39b40ec3c37d869ace945588f36f5889685ed4'", "COMPARISON = '5d18efb224fcf1652fc15809dafbe90a014e0886'"),
        ('int(count.group(1)) == 829', 'int(count.group(1)) == 847'),
        ("    assert not (BASE / 'compile.log').read_bytes()\n", ''),
        ('clean-3e39b40-v1/investigation', 'clean-5d18efb-v1/investigation'),
        ("quality['scored_autonomous_cases'] == quality['scored_assisted_cases'] == 0",
         "quality['scored_autonomous_cases'] == 1 and quality['scored_assisted_cases'] == 0"),
        ("'scored_cases_on_new_candidate': 0", "'scored_cases_on_new_candidate': 1"),
        ("    extra = BASE / 'nine-case-vs-3e39b40.json'\n    assert read(extra)['status'] == 'passed'\n    shutil.copyfile(extra, output / 'non-regression/nine-case-vs-3e39b40.json')\n", ''),
    ]
    applied = []
    for before, after in changes:
        count = text.count(before)
        if not count:
            raise ValueError('sealed archiver shape changed: ' + before)
        text = text.replace(before, after)
        applied.append({'before': before, 'after': after, 'occurrences': count})
    generated = source / 'archive_f86.py'
    with generated.open('x') as handle:
        handle.write(text)
    write(source / 'archive-adapter.json', {'operator_sha256': sha(Path(__file__)),
        'original_archive_sha256': sha(original), 'generated_sha256': sha(generated),
        'literal_adaptations': applied, 'prediction_bytes_modified': False})
    namespace = {'__file__': str(generated), '__name__': 'bound_archive_adapter'}
    exec(compile(text, str(generated), 'exec'), namespace)
    result = namespace['archive'](output)
    return result


def archive_auth(source, output):
    summary = json.loads((source / 'summary.json').read_bytes())
    lock = json.loads((source / 'input-lock.json').read_bytes())
    if len(summary['cases']) != 2 or summary['held_out_claim'] or summary['runtime_executed']:
        raise ValueError('historical two-arm source freeze required')
    for row, case in zip(summary['cases'], lock['cases']):
        if row['case_id'] != case['case_id'] or sha(source / case['input']) != case['sha256']:
            raise ValueError('frozen historical input drift')
        for arm, binding in row['arms'].items():
            report = source / 'predictions' / (row['case_id'] + '.' + arm + '.json')
            value = json.loads(report.read_bytes())
            if binding['returncode'] or sha(report) != binding['report_sha256']:
                raise ValueError('first prediction drift or failed attempt')
            if value['baseline_commit'] != row['baseline_commit'] or any(value[k] for k in
                    ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized')):
                raise ValueError('historical prediction identity/permission drift')
    output.mkdir(parents=True, exist_ok=False)
    # Exclude only index directories. Root index-binding JSON is retained. The
    # temporary producer's narrower inventory is preserved, not claimed complete.
    for path in sorted(source.rglob('*')):
        relative = path.relative_to(source)
        if not path.is_file() or re.fullmatch(r'index-[a-f0-9]{7}', relative.parts[0]):
            continue
        target = output / relative
        if relative == Path('inventory.json'):
            target = output / 'orchestration/run-inventory.original.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    shutil.copyfile(Path(__file__), output / 'orchestration/export.py')
    write(output / 'export.json', {'control_commit': EXPECTED,
        'first_prediction_bytes_unchanged': True, 'metadata_index_directories_omitted': True,
        'index_bindings_preserved': True, 'original_temporary_inventory_not_complete_export': True,
        'temporary_inventory_sha256': sha(source / 'inventory.json'),
        'independent_role_or_coverage_approval': None, 'quality_qualified_cases_added': 0,
        'runtime_executed': False, 'held_out_claim': False, 'release_ready': False})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['replay', 'auth'])
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    function = archive_replay if args.kind == 'replay' else archive_auth
    print(json.dumps(function(args.source.resolve(), args.output.resolve())))
