"""Retry a new clean preparation commit; retain original failed package attempt."""
from pathlib import Path

source = Path(__file__).with_name('package-preparation.py').read_text()
changes = {
    '9997ca5c71e5d45a58f72e1352936ad96fbe396b': '2da09d31454c0c6f6f06c7782b5c6a0c9911b20a',
    'package-9997ca5': 'package-2da09d3',
    'smoke-preparation-9997ca5': 'smoke-preparation-2da09d3',
    'package-preparation.log': 'package-preparation-v2.log',
    'package-preparation-result.json': 'package-preparation-v2-result.json',
}
for old, new in changes.items():
    assert old in source
    source = source.replace(old, new)
exec(compile(source, str(Path(__file__).with_name('package-preparation.py')) + ':v2', 'exec'))
