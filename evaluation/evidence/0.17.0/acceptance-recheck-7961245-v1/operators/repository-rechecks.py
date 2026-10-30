from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
import subprocess
import sys

BASE = Path(__file__).resolve().parent
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
CONTROL = Path('/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/control')
OUT = BASE / 'repository-rechecks'
OUT.mkdir()
env = dict(os.environ, PYTHONPATH=str(CONTROL), PYTHONDONTWRITEBYTECODE='1')
for key in ('RUN_ID', 'RUN_MANIFEST', 'RUN_DIR', 'CIRRODATA_WORKSPACE'):
    env.pop(key, None)
branches = [
    ('branch-3.1', Path('/Users/kingstar158/workspace/doris/doris'), '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'),
    ('branch-4.0', Path('/Users/kingstar158/workspace/doris/doris_4.0'), 'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36'),
    ('branch-4.1', Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41'), '5dbec55b399c2c4323f565bb2c6745cacb574416'),
]

def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(command, log):
    with (OUT / log).open('xb') as stream:
        result = subprocess.run(command, cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, log

def prepare(item):
    branch, original, baseline = item
    original_state = {'head': git(original, 'rev-parse', 'HEAD'), 'status': git(original, 'status', '--porcelain')}
    repo = BASE / (branch + '-source')
    run(['git', 'clone', '--shared', '--no-checkout', str(original), str(repo)], branch + '-clone.log')
    run(['git', '-C', str(repo), 'checkout', '--detach', baseline], branch + '-checkout.log')
    assert git(repo, 'rev-parse', 'HEAD') == baseline and not git(repo, 'status', '--porcelain')
    assert original_state == {'head': git(original, 'rev-parse', 'HEAD'), 'status': git(original, 'status', '--porcelain')}
    print(json.dumps({'event': 'clean_baseline_prepared', 'branch': branch, 'baseline': baseline}), flush=True)
    return branch, repo, baseline

assert not git(CONTROL, 'status', '--porcelain')
with ThreadPoolExecutor(max_workers=3) as pool:
    prepared = list(pool.map(prepare, branches))
repo31 = prepared[0][1]
workspace = BASE / 'nine-case-replay'
run(['make', 'evaluate-localization-repository', f'PYTHON={sys.executable}', f'LOCALIZATION_REPLAY_REPO={repo31}',
     f'LOCALIZATION_REPLAY_WORKSPACE={workspace}', f'LOCALIZATION_REPLAY_REPORT={OUT / "nine-case-replay.json"}',
     f'LOCALIZATION_REPLAY_EVALUATION={OUT / "nine-case-evaluation.json"}'], 'nine-case-replay.log')
run([sys.executable, 'scripts/compare_localization_reports.py',
     '--baseline', str(CONTROL / 'evaluation/baselines/0.10.0/localization-non-regression-baseline.json'),
     '--current', str(OUT / 'nine-case-evaluation.json'), '--output', str(OUT / 'nine-case-comparison.json')], 'nine-case-comparison.log')
print(json.dumps({'event': 'nine_case_repository_replay_complete'}), flush=True)
indexes = {'branch-3.1': workspace / 'repo-index'}
for branch, repo, _ in prepared[1:]:
    index = BASE / (branch + '-index')
    run([sys.executable, 'scripts/build_repo_index.py', '--repo-dir', str(repo), '--output-dir', str(index)], branch + '-index.log')
    indexes[branch] = index
spec = importlib.util.spec_from_file_location('acceptance_context_pack', CONTROL / 'scripts/context_pack.py')
ranker = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ranker
spec.loader.exec_module(ranker)
rows = []
for branch, repo, baseline in prepared:
    index = indexes[branch]
    records = [json.loads(line) for line in (index / 'files.jsonl').read_text().splitlines() if line.strip()]
    symbols = [json.loads(line) for line in (index / 'symbols.jsonl').read_text().splitlines() if line.strip()]
    for family in ('fe', 'be'):
        input_path = ROOT / 'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4' / family / 'run/repair-cycle-input.json'
        previous_path = ROOT / 'evaluation/evidence/0.16.0/context-trimming-clean-99a172c-v1/source-selection-structured' / f'{branch}-{family}-row.json'
        query = json.loads(input_path.read_bytes())['query']
        previous = json.loads(previous_path.read_bytes())
        assert hashlib.sha256(query.encode()).hexdigest() == previous['query_sha256']
        assert baseline == previous['baseline']
        diagnostics = {}
        plan = {'task': {'query': query, 'task_type': 'bugfix'}, 'candidate_root_causes': [], 'patch_permission': {'status': 'investigation_only'}}
        selected = ranker.select_candidate_files(repo, records, [], ranker.tokenize(query), [], ranker.build_symbol_map(symbols),
            plan, 11, 65536, selection_diagnostics=diagnostics)
        protected = set(diagnostics.get('direct_evidence_paths', [])) | set(diagnostics.get('protected_selected_paths', []))
        selected, companions = ranker.expand_direct_cpp_include_companions(repo, selected, {x['path']: x for x in records}, 11, 65536, protected_paths=protected)
        rankings = [{'path': path, 'score': score[0], 'source': score[3], 'reason': score[4],
                     'blob_id': git(repo, 'rev-parse', f'HEAD:{path}'), 'sha256': sha(repo / path)} for path, _, score in selected]
        def core(values):
            return [{k: v for k, v in item.items() if k != 'reason'} for item in values]
        prior = previous['runs']['after']
        row = {'branch': branch, 'family': family, 'baseline': baseline, 'query_sha256': previous['query_sha256'],
            'frozen_input_path': str(input_path), 'frozen_input_sha256': sha(input_path), 'rankings': rankings,
            'selection_diagnostics': diagnostics, 'direct_include_companions': companions,
            'source_read_bytes': sum(min((repo / path).stat().st_size, 65536) for path, _, _ in selected),
            'index_sha256': {name: sha(index / name) for name in ('summary.json', 'files.jsonl', 'symbols.jsonl', 'tests.jsonl')},
            'previous_row_sha256': sha(previous_path), 'core_selection_same': core(rankings) == core(prior['rankings']),
            'diagnostics_same': diagnostics == prior['selection_diagnostics'], 'companions_same': companions == prior['direct_include_companions'],
            'budget_same': sum(min((repo / path).stat().st_size, 65536) for path, _, _ in selected) == prior['source_read_bytes'],
            'edit_authorization_claim': False, 'runtime_claim': False}
        (OUT / f'{branch}-{family}-selection.json').write_text(json.dumps(row, indent=2) + '\n')
        rows.append(row)
        print(json.dumps({'event': 'branch_source_selection_compared', 'branch': branch, 'family': family,
            'core_selection_same': row['core_selection_same'], 'diagnostics_same': row['diagnostics_same']}), flush=True)
    assert git(repo, 'rev-parse', 'HEAD') == baseline and not git(repo, 'status', '--porcelain')
assert not git(CONTROL, 'status', '--porcelain')
summary = {'status': 'passed' if all(all(row[key] for key in ('core_selection_same', 'diagnostics_same', 'companions_same', 'budget_same')) for row in rows) else 'difference_requires_review',
    'control_commit': git(CONTROL, 'rev-parse', 'HEAD'), 'control_clean_before_after': True,
    'nine_case_formal_repository_replay': 'passed', 'cross_branch_source_selection_rows': len(rows),
    'cross_branch_check_scope': 'FE/BE read-only context selection equivalence, not full cross-branch repair or runtime qualification',
    'untracked_user_changes_preserved': True, 'new_held_out_claim': False}
(OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary), flush=True)
