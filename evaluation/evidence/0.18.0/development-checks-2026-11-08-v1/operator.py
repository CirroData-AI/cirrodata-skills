"""Record dirty-control test logs separately from clean commit-bound acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(tests, gates, output):
    text = tests.read_text()
    count = re.search(r'^Ran (\d+) tests in ([\d.]+)s$', text, re.M)
    if not count or not re.search(r'^OK$', text, re.M):
        raise ValueError('completed passing tests required; failed log must be retained')
    for token in ('Skill product valid:', 'Script version inventory valid: 48 scripts',
                  'Localization debt gate valid:', 'Localization evaluation: evaluated',
                  'Findings: blocked=0, error=0'):
        if token not in gates.read_text():
            raise ValueError('development gate missing: ' + token)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(tests, output / 'tests.log')
    shutil.copyfile(gates, output / 'gates.log')
    shutil.copyfile(Path(__file__), output / 'operator.py')
    paths = sorted(p for d in ('cirrodata_skills', 'scripts', 'tests')
                   for p in (ROOT / d).glob('*.py'))
    receipt = {'status': 'development_checks_passed_not_clean_acceptance',
        'base_commit': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']).decode().strip(),
        'worktree_clean': False, 'tests': int(count[1]), 'seconds': float(count[2]),
        'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in paths},
        'tests_sha256': sha(tests), 'gates_sha256': sha(gates),
        'evaluation_archives_not_compiled': True, 'new_independent_labels': 0,
        'quality_accepted': False, 'runtime_executed': False, 'release_ready': False}
    def write(path, data):
        with path.open('x') as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    write(output / 'checks.json', receipt)
    write(output / 'inventory.json', {'files': [{'path': p.name, 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'tests': receipt['tests'], 'inventory_sha256': sha(output / 'inventory.json')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tests', 'gates', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    record(args.tests.resolve(), args.gates.resolve(), args.output.resolve())
