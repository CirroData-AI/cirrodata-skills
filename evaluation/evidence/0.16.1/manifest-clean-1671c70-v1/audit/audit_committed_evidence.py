from pathlib import Path
import hashlib
import json
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
out = Path(__file__).resolve().parent
git = lambda *args: subprocess.check_output(['git', '-C', str(root), *args])
assert not git('status', '--porcelain')
head = git('rev-parse', 'HEAD').decode().strip()
assert head.startswith('1671c70')
tracked = {path.decode() for path in git('ls-files', '-z').split(b'\0') if path}
count = 0
inventories = []
for version in ('0.16.0', '0.16.1'):
    for inventory in sorted((root / 'evaluation/evidence' / version).glob('*/SHA256SUMS')):
        inventories.append(str(inventory.relative_to(root)))
        for line in inventory.read_text().splitlines():
            digest, relative = line.split('  ', 1)
            path = inventory.parent / relative
            assert path.resolve().is_relative_to(inventory.parent.resolve())
            assert path.is_file() and not path.is_symlink()
            assert path.relative_to(root).as_posix() in tracked, path
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
            count += 1
source_hashes = json.loads((root / 'evaluation/evidence/0.16.1/contract-development-v1/source-files-sha256.json').read_text())
for name, digest in source_hashes.items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
unchanged = ('VERSION', 'knowledge-map/localization-rules.yaml', 'release/evidence/0.16.0',
             'evaluation/evidence/0.16.0', 'evaluation/baselines/0.16.0')
assert not git('diff', '--name-only', '4a90184', head, '--', *unchanged)
report = {'status': 'passed', 'consumer_commit': head, 'source_dirty': False,
          'inventory_count': len(inventories), 'tracked_matching_members': count,
          'development_source_hashes_match': len(source_hashes),
          'unchanged_from_parent': list(unchanged), 'inventories': inventories}
(out / 'committed-evidence-audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
