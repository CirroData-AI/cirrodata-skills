from pathlib import Path
import hashlib
import json
import socket
import subprocess
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
OUT = BASE / '69490-baseline'
REPO = BASE / 'branch-4.1-source'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

result = json.loads((OUT / 'baseline-result.json').read_bytes())
observed = {item['id']: item for item in result['observations']}
assert observed['original_1']['status'] == 'query_rejected' and 'offset > 0' in observed['original_1']['stderr']
assert observed['original_2']['status'] == 'semantic_match' and observed['original_2']['actual_rows'] == []
assert observed['original_3']['status'] == 'query_rejected' and 'Unsupported correlated subquery with a LIMIT clause' in observed['original_3']['stderr']
assert result['wrong_result_count'] == 0 and result['query_rejected_count'] == 4
assert len(result['observations']) == 11
assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == result['baseline_commit']
assert subprocess.check_output(['git', '-C', str(REPO), 'status', '--porcelain']) == b''
prior = ROOT / 'evaluation/evidence/0.17.0/followup-c7ca9a7-v1/readonly-69490-v3/investigation-report.json'
snapshots = []
for snapshot in json.loads(prior.read_bytes())['snapshots']:
    path = snapshot['path']
    data = subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:' + path])
    assert hashlib.sha256(data).hexdigest() == snapshot['file_sha256']
    assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD:' + path], text=True).strip() == snapshot['blob_id']
    snapshots.append({'id': snapshot['id'], 'path': path, 'blob_id': snapshot['blob_id'], 'file_sha256': snapshot['file_sha256']})
save('source-applicability-recheck.json', {'status': 'same_exact_baseline_source_facts_confirmed', 'baseline': result['baseline_commit'],
    'prior_investigation_sha256': sha(prior), 'snapshots_verified': snapshots, 'repository_clean': True})
shutdown = json.loads((OUT / 'shutdown-proof.json').read_bytes())
processes = subprocess.check_output(['ps', '-axo', 'pid=,pgid=,command='], text=True)
remaining = [line for line in processes.splitlines() if len(line.split(None, 2)) == 3 and int(line.split(None, 2)[1]) in shutdown['owned_groups']]
assert not remaining
for port in shutdown['expected_ports']:
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('127.0.0.1', port))
save('post-worker-shutdown-proof.json', {'checked_at': datetime.now(timezone.utc).isoformat(), 'owned_groups': shutdown['owned_groups'],
    'remaining_processes': remaining, 'ports_rebind_verified': shutdown['expected_ports'], 'signals_sent': False,
    'original_shutdown_snapshot_preserved': True, 'reason': 'Independent check after child exit completes; original shutdown snapshot captured transient remaining children.'})
assessment = {'status': 'baseline_inapplicable_to_reported_wrong_result', 'case': '69490', 'baseline_commit': result['baseline_commit'],
    'case_classification': 'development; never held-out', 'runtime_healthy': True, 'environment_blocked': False,
    'reported_original_queries': 3, 'reported_queries_wrong_result': 0,
    'reported_queries_rejected_as_unsupported': ['original_1', 'original_3'], 'reported_query_already_semantically_correct': 'original_2',
    'reviewed_assertions_observed': 8, 'reviewed_assertions_rejected': 2, 'reviewed_assertions_semantic_match': 6,
    'source_snapshot_count_rechecked': len(snapshots), 'original_expected_rows_unchanged': True,
    'original_v1_v4_prediction_or_approval_reinterpreted': False, 'existing_candidate_remains_blocked': True,
    'candidate_generated': False, 'patch_or_test_authored': False, 'edit_permission_granted': False,
    'feature_expansion_authorized': False, 'issue_verified': False, 'release_ready': False,
    'finding': 'A single EliminateLimitUnderApply fix cannot demonstrate successful OFFSET/IN-LIMIT semantics on this 4.1 baseline because analysis rejects them first; LIMIT 0 is already handled.',
    'next_decision_required': ['Keep this exact baseline as an honest applicability-blocked development case and explicitly approve the acceptance-scope correction.',
                               'Or provide/freeze an exact supported failing master/history commit and environment, then obtain a new run review and separate Executor approval.'],
    'not_allowed': 'Do not change expected rows into expected errors, reuse the old token for a new baseline, or remove analysis guards to add a feature under bugfix authority.',
    'bound_runtime_result_sha256': sha(OUT / 'baseline-result.json'), 'source_recheck_sha256': sha(OUT / 'source-applicability-recheck.json')}
save('review-assessment.json', assessment)
print(json.dumps(assessment, ensure_ascii=False, indent=2))
