from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import yaml

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
repo = base / 'doris41'
commit = '5dbec55b399c2c4323f565bb2c6745cacb574416'
assert subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain']) == b''
assert subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']) == b''
assert subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip() == commit
head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
baseline = {'schema_version': 'cirrodata.evaluation-baseline/v1', 'product_version': '0.16.1',
    'control_commit': head, 'localization_rules_sha256': sha(root / 'knowledge-map/localization-rules.yaml'),
    'branch_overlays_sha256': sha(root / 'knowledge-map/branch-overlays.yaml'),
    'budget': {'max_context_files': 11, 'max_context_bytes': 262144, 'max_candidate_attempts': 2, 'max_pre_execution_repairs': 1},
    'claim': 'Development-only source-limited first replay of two publicly analyzed problem families. No held-out or runtime claim, no Candidate execution.'}
(base / 'control.json').write_text(json.dumps(baseline, indent=2) + '\n')
settings = {
    68716: ('development-68716-41-v1', 'substring-index-overlap-fe-be', 'be_vectorized',
        "substring_index with negative count and a self-overlapping delimiter returns different values for literal and column arguments in FE constant folding versus BE execution.",
        "4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime applicability unconfirmed",
        "FE literal call returns 'a'; column call and debug_skip_fold_constant=true return the empty string.",
        "Same function arguments should have consistent results for literal folding and column execution; intended delimiter semantics require review."),
    69490: ('development-69490-41-v1', 'correlated-subquery-limit-offset', 'nereids_rewrite',
        'Nereids correlated EXISTS and IN subqueries with LIMIT 0, OFFSET or ORDER BY LIMIT produce rows inconsistent with the stated subquery semantics.',
        'Nereids master (reported); static replay targets exact 4.1.4.1 source commit; branch applicability unconfirmed',
        'All three queries return keys 1 and 2.',
        'EXISTS LIMIT 1 OFFSET 1 returns key 1 only; EXISTS LIMIT 0 returns no rows; IN ORDER BY DESC LIMIT 1 returns key 2 only.')}
for number, (case, family, domain, description, version, actual, expected) in settings.items():
    issue = json.loads((base / f'issue-{number}.json').read_text())
    body = issue['body']
    reproduction = body.split('### How to Reproduce?', 1)[1]
    sql = reproduction.split('```sql', 1)[1].split('```', 1)[0].strip() if '```sql' in reproduction else reproduction.split('```', 1)[1].split('```', 1)[0].strip()
    assert 'CREATE TABLE' in sql and 'SELECT' in sql and 'Suggested fix' not in sql
    input_value = {'schema_version': 'cirrodata.localization-input/v1', 'case_id': case,
        'issue_ref': f'apache/doris#{number}', 'task_type': 'wrong_result_bugfix', 'description': description,
        'reproduction': {'version': version, 'sql': sql, 'actual': actual, 'expected': expected},
        'source_policy': {'historical_patch_available': False, 'labels_available': False}}
    admission = {'schema_version': 'cirrodata.evaluation-admission/v1', 'case_id': case, 'family_id': family,
        'domain': domain, 'branch': 'branch-4.1', 'repository_commit': commit, 'source_kind': 'community',
        'exposure': 'public_solution', 'reviewer': 'codex-public-source-screening',
        'review_evidence': f'Issue body already discloses implementation/root-cause analysis. User explicitly selected development supplementation. Raw issue-{number}.json retained outside producer input; no historical patch supplied. Source replay is not proof of runtime reproduction.',
        'reproduction_ready': True}
    directory = base / 'frozen-inputs' / case
    directory.mkdir(parents=True)
    (directory / 'input.yaml').write_text(yaml.safe_dump(input_value, sort_keys=False, allow_unicode=True))
    (directory / 'admission.json').write_text(json.dumps(admission, indent=2) + '\n')
snapshot = {'recorded_at': datetime.now(timezone.utc).isoformat(), 'source': 'GitHub issue API body/comments/timeline',
    'control_commit': head, 'target_commit': commit, 'public_solution_known_before_replay': True,
    'agent_not_blind_to_public_analysis': True, 'producer_receives_only_sanitized_input': True,
    'no_historical_patch_read_or_supplied': True, 'no_evaluator_label_created_yet': True,
    'files': {p.relative_to(base).as_posix(): sha(p) for p in sorted(base.glob('issue-*.json'))}}
(base / 'source-freeze.json').write_text(json.dumps(snapshot, indent=2) + '\n')
print(json.dumps({'cases': [s[0] for s in settings.values()], 'baseline': baseline}, indent=2))
