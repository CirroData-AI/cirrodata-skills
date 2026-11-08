"""Seal historical extension inputs, old arms and failures; never grant labels."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from evaluation.operators.archive_v018_business_development import verify_inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def freeze(output, groups, extras):
    output.mkdir(parents=True, exist_ok=False)
    omissions = []
    for name, source in groups.items():
        for path in sorted(source.rglob('*')):
            relative = path.relative_to(source)
            if not path.is_file():
                continue
            if relative.parts[0] == 'index' or relative.parts[0].startswith('index-'):
                if len(relative.parts) == 2 and path.name == 'summary.json':
                    target = output / name / 'index-bindings' / (relative.parts[0] + '.original.json')
                else:
                    omissions.append({'group': name, 'path': str(relative), 'size_bytes': path.stat().st_size,
                                      'sha256': sha(path), 'reason': 'rebuildable_bound_index_records'})
                    continue
            else:
                target = output / name / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    for name, source in extras.items():
        target = output / 'diagnostics' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write(output / 'export.json', {'status': 'historical_development_evidence_not_acceptance',
        'original_inputs_and_prediction_bytes_preserved': True, 'omitted_index_records': omissions,
        'old_control_arms_generated_today_not_prospective_predictions': True,
        'original_seventeen_attempts_not_replaced': True, 'fixed_reader_budget_not_increased': True,
        'new_human_approvals': 0, 'quality_qualified_cases_added': 0,
        'runtime_executed': False, 'held_out_claim': False, 'release_ready': False})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--group', action='append', default=[])
    parser.add_argument('--extra', action='append', default=[])
    args = parser.parse_args()
    def items(values):
        result = {}
        for value in values:
            name, path = value.split('=', 1)
            if name in result or Path(name).name != name or name in ('.', '..'):
                raise ValueError('unique single-component export name required')
            result[name] = Path(path).resolve()
        return result
    print(json.dumps(freeze(args.output.resolve(), items(args.group), items(args.extra))))
