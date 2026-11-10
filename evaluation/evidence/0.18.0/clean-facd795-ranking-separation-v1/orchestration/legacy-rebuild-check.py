"""Controlled fresh-ranking rejection; never modify old indexes or source facts."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = 'facd795f7f22880aa286513f2e031422f79dbfd3'
sys.path.insert(0, str(root))
from cirrodata_skills.business_navigation import BusinessSymbols
from cirrodata_skills.index_binding import IndexBindingError, validate_index
from scripts import context_pack

def clean():
    assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip() == commit
    assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
clean()
repo = Path('/private/tmp/v018-protocol-build.Q96p9J/doris31')
index = Path('/private/tmp/v018-helper-clean-6157875-index31')
baseline = '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
before = {str(p.name): sha(p) for p in index.iterdir() if p.is_file()}
binding = validate_index(repo, index, baseline)
assert binding['producer_version'] == '2026-11-09-v2.27-bounded-helper-declarations'
plan = base / 'controlled-empty-plan.json'
with plan.open('x') as handle:
    handle.write('{}\n')
errors = []
for name, action in (
    ('business_symbols', lambda: BusinessSymbols(repo, index, baseline, {})),
    ('bound_context_pack', lambda: context_pack.build_context_pack(SimpleNamespace(
        repo_dir=str(repo), index_dir=str(index), patch_plan=str(plan), base_ref=baseline,
        max_total_context_bytes=4096))),
):
    try:
        action()
    except IndexBindingError as exc:
        assert 'INDEX_DECLARATION_SCOPE_UNBOUND' in str(exc) and 'rebuild' in str(exc)
        errors.append({'consumer': name, 'type': type(exc).__name__, 'message': str(exc)})
    else:
        raise AssertionError('legacy mixed-token index entered fresh ranking')
assert before == {str(p.name): sha(p) for p in index.iterdir() if p.is_file()}
clean()
with (base / 'legacy-rebuild-check.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'control_clean_before_and_after': True,
        'scenario': 'controlled_old_index_fresh_ranking_not_a_new_case', 'rejected': errors,
        'old_index_verifiable_and_unchanged': True, 'new_human_approvals': 0,
        'runtime_executed': False, 'automatic_mutation_authorized': False}, indent=2) + '\n')
print('BOTH_CONSUMERS_REJECTED_UNSCOPED_V227_OLD_BYTES_PRESERVED')
