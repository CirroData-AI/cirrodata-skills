from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import yaml

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0, str(root))
from scripts.replay_localization_cohort import repository_state, control_plane_state
from cirrodata_skills.index_binding import validate_index

out = root / 'evaluation/evidence/development-2026-10-24-two-families-v1'
assert not out.exists()
assert control_plane_state(root)['worktree_clean']
repo = base / 'doris41'
expected = {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
assert repository_state(repo) == expected
binding = validate_index(repo, base / 'replay/repo-index', expected['head'])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
out.mkdir(parents=True)
def copy(source, target):
    dest = out / target
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)

for path in sorted(base.glob('*')):
    if path.is_file() and path.name != 'archive.py':
        copy(path, 'audit/' + path.name)
copy(base / 'archive.py', 'audit/archive.py')
for name in ('frozen-inputs', 'frozen-inputs-v2', 'registry', 'logs'):
    for path in sorted((base / name).rglob('*')):
        if path.is_file():
            copy(path, (Path(name) / path.relative_to(base / name)).as_posix())
for path in sorted((base / 'replay/runs').rglob('*')):
    if path.is_file():
        copy(path, 'replay/runs/' + path.relative_to(base / 'replay/runs').as_posix())
for path in sorted((base / 'replay/inputs').rglob('*')):
    if path.is_file():
        copy(path, 'replay/inputs/' + path.relative_to(base / 'replay/inputs').as_posix())
copy(base / 'replay/repo-index/summary.json', 'replay/repo-index/summary.json')

samples = {
    'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java': (797, 831),
    'be/src/exprs/function/function_string_search.cpp': (379, 548),
    'fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java': (18, 60),
    'fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateSortUnderApply.java': (18, 70),
    'regression-test/suites/function_p0/test_substring_index_columns.groovy': (1, 160),
    'regression-test/data/function_p0/test_substring_index_columns.out': (1, 160),
    'regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy': (85, 108),
    'regression-test/data/nereids_p0/subquery/subquery_unnesting.out': (1, 45),
}
source_records = []
for i, (relative, (start, end)) in enumerate(samples.items(), 1):
    path = repo / relative
    raw = path.read_bytes()
    lines = raw.decode().splitlines()
    actual_end = min(end, len(lines))
    dest = out / f'source-review/{i:02d}.txt'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(''.join(f'{n}: {lines[n - 1]}\n' for n in range(start, actual_end + 1)))
    source_records.append({'path': relative, 'blob': subprocess.check_output(['git', '-C', str(repo), 'rev-parse', expected['head'] + ':' + relative], text=True).strip(),
        'source_sha256': hashlib.sha256(raw).hexdigest(), 'start_line': start, 'end_line': actual_end,
        'snapshot': dest.relative_to(out).as_posix(), 'snapshot_sha256': sha(dest)})
proposals = {
    'review_status': 'proposed_not_human_approved', 'created_after_first_result': True,
    'runtime_verification': 'not_executed', 'version_applicability': 'unknown',
    'cases': [
        {'case_id': 'development-68716-41-v1', 'responsibility_candidates': list(samples)[:2],
         'edit_scope_status': 'unresolved_which_layer_should_change',
         'required_test_proposals': ['regression-test/suites/function_p0/test_substring_index_columns.groovy'],
         'assertion_status': 'new_overlap_and_fold_vs_column_assertions_required', 'exact_required_tests_approved': False},
        {'case_id': 'development-69490-41-v1', 'responsibility_candidates': list(samples)[2:4],
         'edit_scope_status': 'limit_rule_primary_sort_rule_companion_requires_review',
         'required_test_proposals': ['regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy'],
         'assertion_status': 'new_limit_zero_offset_in_top1_and_adjacent_controls_required', 'exact_required_tests_approved': False}
    ]}
(out / 'source-review/proposals.json').write_text(json.dumps(proposals, indent=2) + '\n')
(out / 'source-review/snapshots.json').write_text(json.dumps({'repository': expected, 'files': source_records}, indent=2) + '\n')
summary = json.loads((base / 'summary-development.json').read_text())
assert summary['registered_cases'] == summary['distinct_families'] == 2
assert summary['decisions'] == {'planning_blocked': 2}
assert summary['by_role'] == {'development': {'cases': 2, 'families': 2}}
manifest = {'status': 'first_attempts_frozen_not_passed', 'control_commit': '113fd2bb328d5b15ca92be8211630aec6a3798ec',
    'consumer_source_dirty': False, 'product_version': '0.16.1', 'repository': expected,
    'target_and_control_unchanged_during_replay': True, 'independent_families': 2, 'branch_attempts': 2,
    'first_attempts_recorded': 2, 'full_manifest_predictions': 0, 'planning_blockers': 2,
    'index_binding': binding, 'index_jsonl_omitted': True,
    'index_rebuild': 'Use the exact clean Doris commit and public repo-index control-plane target; saved summary binds omitted JSONL hashes.',
    'development_only': True, 'public_solution_known_before_replay': True, 'agent_not_blind_to_public_analysis': True,
    'producer_received_only_sanitized_issue_and_reproduction': True, 'label_proposals_not_approved': True,
    'candidate_generated': False, 'runtime_executed': False, 'routing_modified': False,
    'held_out_acceptance': 'not_evaluated', 'existing_nine_case_baseline_unchanged': True,
    'read_only_diagnostics': {'68716': 'implementation_clues_found_no_authority', '69490': 'evidence_required_prose_master_false_callable'},
    'first_result_receipts': {case: {name: sha(base / 'registry/evaluation/cases' / case / name) for name in ('input.json', 'prediction.json')}
        for case in ('development-68716-41-v1', 'development-69490-41-v1')}}
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
members = sorted(p for p in out.rglob('*') if p.is_file())
(out / 'SHA256SUMS').write_text(''.join(sha(p) + '  ' + p.relative_to(out).as_posix() + '\n' for p in members))
print(json.dumps({'archive': str(out), 'members': len(members), 'summary': manifest['status']}, indent=2))
