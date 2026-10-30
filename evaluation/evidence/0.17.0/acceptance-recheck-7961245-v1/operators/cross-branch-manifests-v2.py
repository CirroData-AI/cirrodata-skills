"""Give branch children a shared output container, preserving first setup failure."""
from pathlib import Path

source = Path(__file__).with_name('cross-branch-manifests.py').read_text()
changes = {
    "OUT = BASE / 'cross-branch-manifests'": "OUT = BASE / 'cross-branch-manifests-v2'",
    'OUT.mkdir()': 'OUT.mkdir(exist_ok=True)',
}
for old, new in changes.items():
    assert source.count(old) == 1
    source = source.replace(old, new)
exec(compile(source, str(Path(__file__).with_name('cross-branch-manifests.py')) + ':v2', 'exec'))
