"""Freeze one public historical storage input; do not import its analysis as input."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(output):
    output.mkdir(parents=True, exist_ok=False)
    raw = subprocess.check_output(['gh', 'api', 'repos/apache/doris/issues/68715'])
    issue = json.loads(raw)
    if issue['number'] != 68715 or '0c29961f45ee976ef61c6a5dfe7b38b40a6ec131' not in issue['body']:
        raise ValueError('reported issue/baseline identity drift')
    sql = re.search(r'### How to Reproduce\?\s+```sql\n(.*?)```', issue['body'], re.S)
    if not sql:
        raise ValueError('standalone reproduction missing')
    with (output / 'original-issue.json').open('xb') as handle:
        handle.write(raw)
    value = {'schema_version': 'cirrodata.localization-input/v1',
        'case_id': 'historical-storage-68715-v1', 'issue_ref': 'apache/doris#68715', 'task_type': 'bugfix',
        'description': 'An inverted index on FLOAT/DOUBLE makes comparisons of negative zero disagree with the same column scan. Index enabled and disabled must return identical rows.',
        'reproduction': {'sql': sql[1], 'operation': 'Single FE/BE; default V3 inverted index format. Compare identical indexed and plain rows and repeat with index querying disabled.',
            'actual': 'With the index, equality and greater-or-equal to zero omit the negative-zero row; less-than and not-equal include it.',
            'expected': 'Negative zero compares equal to positive zero; each indexed predicate agrees with the ordinary column scan.'},
        'source_policy': {'historical_patch_available': False, 'labels_available': False}}
    def write(name, data):
        with (output / name).open('x') as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    write('input.json', value)
    write('input-lock.json', {'format': 'historical-storage-development-extension/v1',
        'cases': [{'case_id': value['case_id'], 'input': 'input.json', 'sha256': sha(output / 'input.json'),
            'baseline_commit': '0c29961f45ee976ef61c6a5dfe7b38b40a6ec131',
            'original_issue_sha256': sha(output / 'original-issue.json'),
            'classification': 'historical_development_not_held_out', 'independent_approval': None,
            'eligible_for_quality_gate': False}], 'original_seventeen_attempts_preserved': True,
        'original_thresholds_unchanged': True, 'runtime_executed': False, 'release_ready': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    print(sha(output / 'input.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    prepare(parser.parse_args().output.resolve())
