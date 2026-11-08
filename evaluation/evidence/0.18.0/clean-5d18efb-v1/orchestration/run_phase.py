"""Explicit evaluation-only adapter; never changes the clean product checkout."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
EXPECTED = '5d18efb224fcf1652fc15809dafbe90a014e0886'
COMPARISON = '3e39b40ec3c37d869ace945588f36f5889685ed4'
REPOS = {
    '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537': Path('/private/tmp/v018-protocol-build.Q96p9J/doris31'),
    '5dbec55b399c2c4323f565bb2c6745cacb574416': Path('/private/tmp/v018-protocol-build.Q96p9J/doris41'),
    'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36': Path('/private/tmp/v018-clean-758b02e.t399O5/doris40'),
}
phase = sys.argv[1]
assert phase in ('investigation', 'recovery', 'non-regression')
sys.path.insert(0, str(CONTROL))
source = CONTROL / 'evaluation/operators/replay_v018_exact_control.py'
spec = importlib.util.spec_from_file_location('exact', source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.clean(CONTROL, EXPECTED)
receipt = {'control_commit': EXPECTED, 'control_worktree_clean': True,
    'source': str(source.relative_to(CONTROL)), 'source_sha256': module.sha(source),
    'adapter_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'configuration_overrides': {'COMPARISON': {'old': module.COMPARISON, 'new': COMPARISON},
        'COMPARISON_ARCHIVE': {'old': module.COMPARISON_ARCHIVE, 'new': 'clean-3e39b40-v1'}},
    'repositories': {c: str(p) for c, p in REPOS.items()},
    'scope': 'read_only_evaluation_orchestration_only', 'product_sources_modified': False}
with (BASE / (phase + '-adapter.json')).open('x') as handle:
    handle.write(json.dumps(receipt, indent=2) + '\n')
module.COMPARISON = COMPARISON
module.COMPARISON_ARCHIVE = 'clean-3e39b40-v1'
module.run(BASE, EXPECTED, phase, REPOS)
