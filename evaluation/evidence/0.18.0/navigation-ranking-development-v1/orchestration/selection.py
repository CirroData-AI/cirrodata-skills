"""Six exact queries, new indexes, development-only selection comparison."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
os.environ['CIRRODATA_SKILLS_ROOT'] = str(root)
from scripts import context_pack as ranker
from cirrodata_skills.index_binding import validate_index

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args]).decode().strip()

def save(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

out = base / 'selection'; out.mkdir(exist_ok=False)
rows = []
environments = [
    ('branch-3.1', '/private/tmp/v018-protocol-build.Q96p9J/doris31', '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537', '/private/tmp/v018-navigation-roles-index31-v1'),
    ('branch-4.0', '/private/tmp/v018-retrieval-clean.QQXOfu/doris40', 'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36', '/private/tmp/v018-navigation-roles-index40-v1'),
    ('branch-4.1', '/private/tmp/v018-protocol-build.Q96p9J/doris41', '5dbec55b399c2c4323f565bb2c6745cacb574416', '/private/tmp/v018-navigation-roles-index41-v1'),
]
for branch, repo_name, baseline, index_name in environments:
    repo, index = Path(repo_name), Path(index_name)
    binding = validate_index(repo, index, baseline)
    assert binding['producer_version'] == '2026-11-09-v2.28-navigation-only-declarations'
    assert not git(repo, 'status', '--porcelain', '--untracked-files=all')
    save(out / (branch + '-binding.json'), binding)
    files = [json.loads(line) for line in (index / 'files.jsonl').read_text().splitlines()]
    symbols = [json.loads(line) for line in (index / 'symbols.jsonl').read_text().splitlines()]
    for family in ('fe', 'be'):
        name = branch + '-' + family + '.json'
        previous_path = root / 'evaluation/evidence/0.18.0/clean-f86ca92-v1/non-regression' / name
        drift_path = root / 'evaluation/evidence/0.18.0/clean-6157875-helper-index-v1/non-regression/evidence' / name
        previous, drift = json.loads(previous_path.read_bytes()), json.loads(drift_path.read_bytes())
        input_path = root / 'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4' / family / 'run/repair-cycle-input.json'
        query = json.loads(input_path.read_bytes())['query']
        assert hashlib.sha256(query.encode()).hexdigest() == previous['query_sha256'] == drift['query_sha256']
        diagnostics = {}
        plan = {'task': {'query': query, 'task_type': 'bugfix'}, 'candidate_root_causes': [],
                'patch_permission': {'status': 'investigation_only'}}
        selected = ranker.select_candidate_files(repo, files, [], ranker.tokenize(query), [],
            ranker.build_symbol_map(symbols), plan, 11, 65536, selection_diagnostics=diagnostics)
        protected = set(diagnostics.get('direct_evidence_paths', [])) | set(diagnostics.get('protected_selected_paths', []))
        selected, companions = ranker.expand_direct_cpp_include_companions(repo, selected,
            {r['path']: r for r in files}, 11, 65536, protected_paths=protected)
        rankings = [{'path': path, 'score': score[0], 'source': score[3], 'reason': score[4],
                     'blob_id': git(repo, 'rev-parse', baseline + ':' + path), 'sha256': sha(repo / path)}
                    for path, _, score in selected]
        def core(values):
            return [{k: v for k, v in row.items() if k != 'reason'} for row in values]
        cost = sum(min((repo / path).stat().st_size, 65536) for path, _, _ in selected)
        row = {'branch': branch, 'family': family, 'baseline_commit': baseline,
            'classification': 'uncommitted_development_not_clean_acceptance',
            'query_sha256': previous['query_sha256'], 'index_binding': binding,
            'rankings': rankings, 'diagnostics': diagnostics, 'companions': companions,
            'prior_report_sha256': sha(previous_path), 'preserved_drift_report_sha256': sha(drift_path),
            'core_selection_same_as_pre_enrichment': core(rankings) == core(previous['rankings']),
            'diagnostics_same_as_pre_enrichment': diagnostics == previous['diagnostics'],
            'companions_same_as_pre_enrichment': companions == previous['companions'],
            'budget_same_as_pre_enrichment': cost == previous['source_read_bytes'],
            'source_read_bytes': cost, 'quality_metrics_calculated': False,
            'automatic_mutation_authorized': False}
        save(out / name, row); rows.append(row)
        print(branch, family, 'RESTORED' if all(row[k] for k in (
            'core_selection_same_as_pre_enrichment', 'diagnostics_same_as_pre_enrichment',
            'companions_same_as_pre_enrichment', 'budget_same_as_pre_enrichment')) else 'DIFFERENCE_RETAINED', flush=True)
    assert not git(repo, 'status', '--porcelain', '--untracked-files=all')
save(out / 'summary.json', {'classification': 'uncommitted_development_not_clean_acceptance',
    'cases': rows, 'new_held_out_claim': False, 'quality_metrics_calculated': False,
    'runtime_executed': False, 'release_ready': False})
