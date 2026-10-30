from pathlib import Path
import json
import shutil

workspace = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay')
repo = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
scratch = Path('/private/tmp/v017-candidates-zb2dzbp3/scratch-68716')
assert not scratch.exists()
manifest = json.loads((workspace / 'runs/development-68716-41-v4/patch-apply/patch-edit-manifest.json').read_bytes())
for relative in manifest['allowed_files'] + manifest['allowed_test_files']:
    target = scratch / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / relative, target)
print(scratch)
