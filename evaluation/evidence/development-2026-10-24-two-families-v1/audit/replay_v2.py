from pathlib import Path
import hashlib
import json

base = Path(__file__).resolve().parent
original = (base / 'replay.py').read_text()
updated = original.replace("base / 'frozen-inputs' / case", "base / 'frozen-inputs-v2' / case")
assert updated != original
(base / 'replay-operator-adaptation.json').write_text(json.dumps({
    'reason': 'Use the section-bounded input preparation directory; no producer logic or frozen input modification.',
    'original_sha256': hashlib.sha256(original.encode()).hexdigest(),
    'adapted_sha256': hashlib.sha256(updated.encode()).hexdigest()}, indent=2) + '\n')
exec(compile(updated, str(base / 'replay.py'), 'exec'))
