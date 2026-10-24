from pathlib import Path
import hashlib
import json

base = Path(__file__).resolve().parent
original = (base / 'prepare_inputs.py').read_text()
updated = original.replace("reproduction = body.split('### How to Reproduce?', 1)[1]", "reproduction = body.split('### How to Reproduce?', 1)[1].split('### Anything Else?', 1)[0]")
updated = updated.replace("base / 'frozen-inputs' / case", "base / 'frozen-inputs-v2' / case")
assert updated != original
(base / 'input-preparation-failure.json').write_text(json.dumps({
    'stage': 'operator_preparation_before_any_input_receipt_or_prediction',
    'failure': 'Issue 69490 has an unclosed SQL fence; naive fence extraction included its following root-cause section. Explicit isolation assertion rejected it.',
    'producer_invoked': False, 'prediction_created': False,
    'resolution': 'Bound extraction by the How to Reproduce section before parsing the SQL fence. Preserve original helper and first prepared 68716 bytes; prepare both inputs under a new directory.',
    'original_operator_sha256': hashlib.sha256(original.encode()).hexdigest(),
    'adapted_operator_sha256': hashlib.sha256(updated.encode()).hexdigest()}, indent=2) + '\n')
exec(compile(updated, str(base / 'prepare_inputs.py'), 'exec'))
