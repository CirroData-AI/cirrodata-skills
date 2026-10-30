"""Rebuild from clean evidence-scaffold commit; retain both blocked attempts."""
from pathlib import Path

source = Path(__file__).with_name('package-preparation.py').read_text()
for old, new in {
    '9997ca5c71e5d45a58f72e1352936ad96fbe396b': '94f657c11a6a6f6588d1807b59860ee3d63c6bb8',
    'package-9997ca5': 'package-94f657c',
    'smoke-preparation-9997ca5': 'smoke-preparation-94f657c',
    'package-preparation.log': 'package-preparation-v3.log',
    'package-preparation-result.json': 'package-preparation-v3-result.json',
}.items():
    assert old in source
    source = source.replace(old, new)
exec(compile(source, str(Path(__file__).with_name('package-preparation.py')) + ':v3', 'exec'))
