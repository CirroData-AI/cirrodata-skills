"""Correct the operator's selector-shape assumption; preserve v1 unchanged."""
from pathlib import Path

source = Path(__file__).with_name('formal-verify.py').read_text()
changes = {
    "RESUME = BASE / 'formal-verification-v1'": "RESUME = BASE / 'formal-verification-v2'",
    "selected.get('tiers'), dict)": "selected.get('selected_tests'), dict)",
    "selected['tiers'].get(tier, [])": "selected['selected_tests'].get(tier, [])",
    "    fe_start = json.loads((RESUME / 'lifecycle.jsonl').read_text().splitlines()[1]) if False else None\n": "",
    "        'DEPLOYED_FE_VERSION=4.1.4.1-5dbec55b-candidate-jar-5c5ac1bc', f'FE_START_TIME={fe_start}',":
    "        'DEPLOYED_FE_VERSION=' + dict(zip(json.loads((RESUME / 'frontends.json').read_text())['raw'].splitlines()[0].split('\\t'), json.loads((RESUME / 'frontends.json').read_text())['raw'].splitlines()[1].split('\\t')))['Version'], f'FE_START_TIME={fe_start}',",
}
for old, new in changes.items():
    assert source.count(old) == 1, old
    source = source.replace(old, new)
exec(compile(source, str(Path(__file__).with_name('formal-verify.py')) + ':v2-adapted', 'exec'))
