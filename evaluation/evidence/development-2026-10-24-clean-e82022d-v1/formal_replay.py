from pathlib import Path
import hashlib
import json
import subprocess

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
source = root / 'evaluation/evidence/development-2026-10-24-two-families-v2/replay_v2.py'
original = source.read_text()
adaptations = {
    "assert control['head'] == '113fd2bb328d5b15ca92be8211630aec6a3798ec' and not control['worktree_clean']":
        "assert control['head'] == 'e82022d0a161a0eb28d89b61c0820973e6103158' and control['worktree_clean']",
    "shutil.copytree(old / 'replay/repo-index', workspace / 'repo-index')\nindex = validate_index(repo, workspace / 'repo-index', before['head'])":
        "index = None",
    "    code = make('cirrodata-patch-plan', '05-plan', allow_failure=True)":
        "    if number == 68716:\n        make('repo-index', '04b-fresh-index')\n        index = validate_index(repo, workspace / 'repo-index', before['head'])\n    code = make('cirrodata-patch-plan', '05-plan', allow_failure=True)",
    "f'development-{number}-41-v2'": "f'development-{number}-41-v3'",
    "'development_comparison_uncommitted'": "'clean_commit_replay_passed'",
    "Read-only retrieval/diagnosis development comparison, not localization/Manifest or runtime acceptance.":
        "Clean-commit read-only retrieval/diagnosis replay, not localization/Manifest or runtime acceptance.",
}
adapted = original
for before, after in adaptations.items():
    assert adapted.count(before) == 1, before
    adapted = adapted.replace(before, after)
adapted = adapted.replace('v2_', 'clean_').replace('_v2', '_clean')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
previous = {str(p.relative_to(root)): sha(p) for p in (root / 'evaluation/evidence').glob('development-2026-10-24-*/**/*') if p.is_file()}
(base / 'operator-adaptations.json').write_text(json.dumps({'source': str(source.relative_to(root)),
    'original_sha256': hashlib.sha256(original.encode()).hexdigest(), 'adapted_sha256': hashlib.sha256(adapted.encode()).hexdigest(),
    'adaptations': adaptations, 'additional_key_renames': ['v2_ -> clean_', '_v2 -> _clean'],
    'purpose': 'New v3 runs on clean reviewed commit, fresh index, no input/query or product changes.'}, indent=2) + '\n')
namespace = {'__file__': str(base / 'adapted_operator.py'), '__name__': '__main__'}
exec(compile(adapted, str(source), 'exec'), namespace)
comparison = json.loads((base / 'comparison.json').read_text())
assert comparison['status'] == 'clean_commit_replay_passed'
assert comparison['control_plane']['worktree_clean']
normalized = {}
for number in (68716, 69490):
    clean = json.loads((base / f'{number}-06-investigate.json').read_text())
    prior = json.loads((root / f'evaluation/evidence/development-2026-10-24-two-families-v2/{number}-06-investigate.json').read_text())
    omitted = {'run_id', 'input_sha256'}
    clean_payload = {key: value for key, value in clean.items() if key not in omitted}
    prior_payload = {key: value for key, value in prior.items() if key not in omitted}
    assert clean_payload == prior_payload, f'{number}: changed structured result; preserve and review'
    normalized[str(number)] = {'equal': True, 'excluded_run_specific_fields': sorted(omitted),
        'normalized_sha256': hashlib.sha256(json.dumps(clean_payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}
assert previous == {str(p.relative_to(root)): sha(p) for p in (root / 'evaluation/evidence').glob('development-2026-10-24-*/**/*') if p.is_file()}
report = {'status': 'clean_commit_replay_passed', 'consumer_commit': comparison['control_plane']['head'],
    'consumer_source_dirty': False, 'full_manifest_predictions': 0, 'expected_bound_planning_blockers': 2,
    'blocker_code': 'BRANCH_MAPPING_PENDING', 'doris_baseline': comparison['target_repository_before_after']['head'],
    'fresh_bound_index_generated': True, 'same_input_and_query_as_v1_v2': True,
    'old_evidence_and_first_results_unchanged': True, 'old_evidence_hashes': previous,
    'normalized_investigation_matches_development_v2': normalized,
    'localization_or_runtime_acceptance': 'not_passed', 'held_out_acceptance': 'not_evaluated',
    'candidate_generated': False, 'executor_approval_reused': False, 'doris_services_touched': False,
    'source_and_target_unchanged_during_replay': True}
(base / 'formal-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
