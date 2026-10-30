from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
entries = subprocess.check_output(['git', 'ls-files', '--stage', '-z'], cwd=ROOT).split(b'\0')
index = {}
for entry in entries:
    if not entry:
        continue
    metadata, path = entry.split(b'\t', 1)
    mode, blob, stage = metadata.split()
    assert stage == b'0'
    index[path.decode()] = (mode, blob.decode())
members = {}
for inventory in (ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        path = (inventory.parent / relative).relative_to(ROOT).as_posix()
        assert path in index and index[path][0] in (b'100644', b'100755'), path
        members[path] = expected
    members[inventory.relative_to(ROOT).as_posix()] = hashlib.sha256(inventory.read_bytes()).hexdigest()
blobs = sorted({index[path][1] for path in members})
result = subprocess.run(['git', 'cat-file', '--batch'], cwd=ROOT,
                        input=('\n'.join(blobs) + '\n').encode(), stdout=subprocess.PIPE, check=True)
offset = 0
digests = {}
for blob in blobs:
    end = result.stdout.index(b'\n', offset)
    identity, kind, size = result.stdout[offset:end].split()
    assert identity.decode() == blob and kind == b'blob'
    offset = end + 1
    raw = result.stdout[offset:offset + int(size)]
    digests[blob] = hashlib.sha256(raw).hexdigest()
    offset += int(size) + 1
assert offset == len(result.stdout)
for path, expected in members.items():
    assert digests[index[path][1]] == expected, path
changed = subprocess.check_output(['git', 'diff', '--cached', '--name-only', '-z'], cwd=ROOT).decode().split('\0')
assert not any(path.endswith(('.jar', '.class', '.a', '.o', '.dylib', '.sqlite')) for path in changed if path)
report = {'status': 'index_frozen_bytes_match', 'frozen_members_and_inventories': len(members),
          'staged_paths': len([p for p in changed if p]), 'binary_runtime_artifacts_staged': False}
target = Path(__file__).with_name('index-proof.json')
with target.open('x') as stream:
    json.dump(report, stream, indent=2)
    stream.write('\n')
print(json.dumps(report))
