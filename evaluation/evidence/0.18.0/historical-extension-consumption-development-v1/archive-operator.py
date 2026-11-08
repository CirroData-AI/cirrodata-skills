"""Keep extension-consumer development evidence separate from clean acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.operators.archive_v018_business_development import verify_inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(data, audit, audit_log, suite_log, targeted_log, output):
    binding = json.loads((data / 'binding.json').read_bytes())
    if (binding['status'] != 'development_extension_consumption_not_release_acceptance' or
            binding['original_attempts'] != 17 or binding['historical_extension_attempts'] != 3 or
            binding['new_human_approvals'] or binding['release_ready']):
        raise ValueError('non-authorizing development comparison required')
    counts = []
    for log in (suite_log, targeted_log):
        found = re.search(rb'Ran (\d+) tests in ([\d.]+)s\s+OK', log.read_bytes())
        if found is None:
            raise ValueError('complete passing logs required')
        counts.append({'count': int(found[1]), 'seconds': float(found[2]), 'sha256': sha(log)})
    verify_inventory(data)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(data, output / 'data')
    for path, name in ((audit, 'coverage-gaps.json'), (audit_log, 'coverage-audit.log'),
                       (suite_log, 'tests.log'), (targeted_log, 'targeted-gap-tests.log')):
        shutil.copyfile(path, output / name)
    shutil.copyfile(Path(__file__), output / 'archive-operator.py')
    shutil.copyfile(Path(__file__).with_name('audit_v018_coverage_gaps.py'), output / 'audit-operator.py')
    metadata = {'status': binding['status'], 'full_suite': counts[0], 'additional_targeted_tests': counts[1],
        'source_comparison_inventory_sha256': sha(data / 'inventory.json'),
        'initial_audit_command_rejected_wrong_reference_hash_before_output': True,
        'retry_used_calculated_actual_batch_and_receipt_hashes': True,
        'new_human_approvals': 0, 'quality_status': 'blocked', 'release_ready': False}
    (output / 'binding.json').write_text(json.dumps(metadata, indent=2) + '\n')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    (output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'), **metadata}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('data', 'audit', 'audit-log', 'suite-log', 'targeted-log', 'output'):
        parser.add_argument('--' + key, required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(archive(args.data.resolve(), args.audit.resolve(), args.audit_log.resolve(),
        args.suite_log.resolve(), args.targeted_log.resolve(), args.output.resolve())))
