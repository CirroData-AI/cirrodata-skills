"""Adapt the preserved v1 operator recipe; no product or input semantics change."""
from pathlib import Path
import hashlib
import json

source = Path(__file__).with_name('formal_replay.py')
adaptations = {
    "workspace = base / role": "workspace = base / (role + '-v2')",
    "'-manifest-v1'": "'-manifest-v2'",
    "inputs = workspace / 'inputs'": "inputs = workspace / 'inputs' / run_id",
    "inputs.mkdir()": "inputs.mkdir(parents=True)",
}
original = source.read_text()
adapted = original
for before, after in adaptations.items():
    assert adapted.count(before) == 1, before
    adapted = adapted.replace(before, after)
receipt = Path(__file__).with_suffix('.adaptations.json')
if not receipt.exists():
    receipt.write_text(json.dumps({'original_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'adaptations': adaptations, 'adapted_sha256': hashlib.sha256(adapted.encode()).hexdigest(),
        'reason': 'v1 operator input path was outside the required inputs/RUN_ID directory; bootstrap correctly refused it.'}, indent=2) + '\n')
exec(compile(adapted, str(source), 'exec'))
