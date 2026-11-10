"""Verify newly built index bytes and the complete legacy ranking projection."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = 'facd795f7f22880aa286513f2e031422f79dbfd3'
assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip() == commit
assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
rows = []
for branch, short in (('3.1', '31'), ('4.0', '40'), ('4.1', '41')):
    index = base / ('index-branch-' + branch)
    binding = load(index / 'summary.json')['repository_binding']
    prior = root / 'evaluation/evidence/0.18.0/navigation-ranking-development-v1/index-audit' / ('branch-' + short + '-summary.json')
    old = load(prior)['repository_binding']
    assert binding['head_sha'] == old['head_sha']
    assert binding['producer_version'] == '2026-11-09-v2.28-navigation-only-declarations'
    for name, digest in binding['index_files_sha256'].items():
        assert sha(index / name) == digest == old['index_files_sha256'][name]
    rows.append({'branch': branch, 'baseline': binding['head_sha'], 'newly_built_index': str(index),
        'same_content_as_development': True, 'new_command_log_sha256': sha(base / ('index-' + branch + '.log')),
        'binding': binding, 'execution': 'fresh_rebuild_after_clean_commit_not_reused_development_directory'})
new31 = base / 'index-branch-3.1'
legacy = Path('/private/tmp/v018-final-clean.iFa2g6/investigation/index-7f5ba43')
digest = hashlib.sha256(); navigation = 0
for raw in (new31 / 'symbols.jsonl').read_bytes().splitlines(keepends=True):
    if load_row := json.loads(raw):
        if load_row.get('retrieval_role') is None:
            digest.update(raw)
        else:
            assert load_row['retrieval_role'] == 'navigation_only'
            navigation += 1
assert navigation == 8878 and digest.hexdigest() == sha(legacy / 'symbols.jsonl')
equal_files = {name: sha(legacy / name) == sha(new31 / name)
               for name in ('files.jsonl', 'tests.jsonl', 'relations.jsonl')}
assert all(equal_files.values())
assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
with (base / 'projection-proof.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'control_clean_before_and_after': True,
        'fresh_index_rebuilds': rows, 'complete_3.1_legacy_symbols_projection_sha256': digest.hexdigest(),
        'legacy_files_tests_relations_byte_identical': equal_files, 'navigation_declarations_retained': navigation,
        'semantic_quality_or_authorization_claim': False, 'quality_metrics_calculated': False}, indent=2) + '\n')
print('FRESH_INDEX_BYTES_AND_COMPLETE_LEGACY_31_RANKING_PROJECTION_VERIFIED')
