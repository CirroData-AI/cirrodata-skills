from pathlib import Path
import hashlib
import json
import sys
sys.path.insert(0, '/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
from scripts.validate_artifact_contract import validate_path
from scripts.patch_executor import validate_manifest, PatchExecutorError
from scripts.replay_localization_cohort import control_plane_state, repository_state
from cirrodata_skills.run_status import build_status

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk')
report = json.loads((base / 'formal/formal-report.json').read_text())
previous = json.loads((root / 'evaluation/evidence/0.17.0/clean-bfdbd4e-v4-first/formal/formal-report.json').read_text())
workspace = base / 'formal/replay'
rows = []
for case, old in zip(report['cases'], previous['cases']):
    run = workspace / 'runs' / case['run_id']
    manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
    artifacts = ['evidence.yaml', 'patch-plan.json', 'context-pack/context-pack.json',
                 'spec-change/spec-change.json', 'patch-apply/patch-edit-manifest.json', 'investigation.json']
    contracts = [validate_path(run / path, root / 'schemas') for path in artifacts]
    assert all(value['status'] == 'pass' for value in contracts), contracts
    status = build_status(workspace, case['run_id'])
    assert status['authoritative_stage'] == 'semantic_review' and status['worktree_mutation_allowed'] is False, status
    try:
        validate_manifest(manifest)
        raise AssertionError('pending Manifest must not reach Executor')
    except PatchExecutorError as exc:
        blocked = str(exc)
    assert case['pending'] == old['pending'] and case['required_tests'] == old['required_tests']
    assert case['same_input'] and case['same_query'] and case['allowed_files'] == []
    rows.append({'issue': case['issue'], 'contracts': contracts, 'status': status,
                 'executor_pending_rejected': blocked, 'same_scope_tests_as_bfdbd4e': True,
                 'human_approval_granted': False, 'review_token': case['review_token']})
assert control_plane_state(root) == report['control']
assert repository_state(Path(report['index']['repo_dir'])) == report['repository']
old_archives = []
for archive in sorted((root / 'evaluation/evidence/0.17.0').iterdir()):
    for line in (archive / 'SHA256SUMS').read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert hashlib.sha256((archive / relative).read_bytes()).hexdigest() == expected
    old_archives.append(archive.name)
result = {'consumer_commit': report['control']['head'], 'worktree_clean': True,
          'source_and_target_unchanged': True, 'cases': rows, 'previous_archives_verified': old_archives,
          'runtime_executed': False, 'candidate_generated': False, 'held_out_claim': False,
          'full_reviewed_manifest_acceptance': False}
(base / 'preapproval-consumer-checks.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'commit': result['consumer_commit'], 'cases': [{'issue': r['issue'], 'token': r['review_token']} for r in rows]}, indent=2))
