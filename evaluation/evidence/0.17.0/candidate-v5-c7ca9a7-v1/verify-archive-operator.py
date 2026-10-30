from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
CONTROL = BASE / 'control'
WORKSPACE = BASE / 'replay'
RUN_ID = 'development-68716-41-v5'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OUT = BASE / 'v5-candidate-evidence'
DEST = ROOT / 'evaluation/evidence/0.17.0/candidate-v5-c7ca9a7-v1'
sys.path.insert(0, str(CONTROL))
from cirrodata_skills.localization_review import validate_consumed_review
from cirrodata_skills.run_status import build_status
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path

def load(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path, value):
    assert not path.exists(), 'append-only: ' + str(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
candidate = load(OUT / 'candidate-report.json')
prepared = load(OUT / 'prepare-report.json')
assert candidate['status'] == 'candidate_ready' and candidate['repairs_used'] == 0
assert control_plane_state(CONTROL) == candidate['control']
assert repository_state(REPO) == candidate['repository']
assert not DEST.exists()
quality_path = RUN / 'candidate-quality/candidate-quality-report.json'
quality = load(quality_path)
assert quality['status'] == 'passed' and quality['blockers'] == []
assert len(quality['checks']) == 15 and all(item['status'] == 'pass' for item in quality['checks'])
assert quality['decision']['human_review_required'] is True
assert not (RUN / 'patch-execution').exists()
manifest = load(RUN / 'patch-apply/patch-edit-manifest.json')
assert len(validate_consumed_review(CONTROL, manifest)) == 8
assert sha(RUN / 'patch-apply/patch-edit-manifest.json') == candidate['manifest_sha256']
assert all(sha(Path(path)) == value for path, value in prepared['parent_hashes'].items())
contracts = [validate_path(RUN / relative, CONTROL / 'schemas') for relative in [
    'localization-review/approved-review.json', 'patch-apply/patch-edit-manifest.json',
    'agent-patch-loop/loop-state.json', 'patch-proposal/patch-proposal.json',
    'candidate-quality/candidate-quality-report.json', 'agent-patch-loop/attempts/attempt-01-decision.json']]
assert all(item['status'] == 'pass' for item in contracts), contracts
env = dict(os.environ)
env['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
env['PYTHONPATH'] = str(CONTROL)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []
for profile in ('patch-ready', 'patch-proposed'):
    args = ['-m', 'cirrodata_skills.cli', 'make', '--workspace', str(WORKSPACE), 'validate-artifacts-strict',
            f'RUN_ID={RUN_ID}', f'CIRRODATA_REPO={REPO}', f'BASE_REF={candidate["repository"]["head"]}',
            f'ARTIFACT_PROFILE={profile}']
    commands.append(args)
    with (OUT / f'05-{profile}-strict.log').open('x') as stream:
        result = subprocess.run([sys.executable, *args], cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, profile
args = ['-m', 'unittest', 'tests.test_v017_review_bridge', 'tests.test_candidate_quality_gate', 'tests.test_candidate_cycle']
commands.append(args)
with (OUT / '06-targeted-engineering-tests.log').open('x') as stream:
    result = subprocess.run([sys.executable, *args], cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0
verified = 0
for directory in (ROOT / 'evaluation/evidence/0.17.0').iterdir():
    if not directory.is_dir():
        continue
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(directory / relative) == expected
        verified += 1
assert control_plane_state(CONTROL) == candidate['control']
assert repository_state(REPO) == candidate['repository']
assert all(sha(Path(path)) == value for path, value in prepared['parent_hashes'].items())
status = build_status(WORKSPACE, RUN_ID)
report = {'status': 'candidate_static_acceptance_pass', 'run_id': RUN_ID,
    'control': candidate['control'], 'repository': candidate['repository'],
    'manifest_sha256': candidate['manifest_sha256'], 'candidate_patch_sha256': candidate['patch_sha256'],
    'quality_sha256': sha(quality_path), 'proposal_quality_checks_passed': len(quality['checks']),
    'reviewed_assertions_matched': 8, 'contracts': contracts, 'strict_profiles_passed': ['patch-ready', 'patch-proposed'],
    'engineering_tests_log': '06-targeted-engineering-tests.log', 'run_status': status,
    'prior_archive_checksum_entries_verified': verified, 'parents_and_target_unchanged': True,
    'attempt_number': 1, 'repairs_used': 0, 'prior_v4_exhausted_preserved': True,
    'executor_approved': False, 'executor_token_generated': False, 'patch_applied_to_doris': False,
    'runtime_executed': False, 'held_out_claim': False, 'release_ready_claim': False, 'commands': commands}
dump(OUT / 'acceptance-report.json', report)
shutil.copy2(Path(__file__), OUT / 'verify-archive-operator.py')
DEST.mkdir()
for path in sorted(OUT.iterdir()):
    if path.is_file():
        shutil.copy2(path, DEST / path.name)
for name in ('localization-review', 'patch-apply', 'agent-patch-loop', 'candidate', 'patch-proposal', 'candidate-quality'):
    shutil.copytree(RUN / name, DEST / 'runs' / RUN_ID / name)
note = {'status': report['status'], 'classification': 'development/post-correction qualification; not held-out',
    'parent_review_archive': '../followup-c7ca9a7-v1', 'old_failed_candidate_archive': '../candidate-c7ca9a7-v1',
    'control_commit': candidate['control']['head'],
    'authority': 'Exact v5 human semantic approval plus separately granted limited Candidate generation/static checks. No Executor authorization.',
    'source': 'Candidate freshly authored from the exact baseline and current v5 reviewed plans. No v4 Candidate or historical patch used as input.',
    'format': 'Git no-index diff preserves EOF markers; golden sections inserted before existing sections. No gate relaxed.',
    'paths': 'Absolute paths preserved in receipts/lineage; audit archive, not relocated executable run.',
    'runtime_executed': False, 'held_out_claim': False, 'release_ready_claim': False}
dump(DEST / 'archive-note.json', note)
files = {str(path.relative_to(DEST)): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
dump(DEST / 'manifest.json', {'status': report['status'], 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
(DEST / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'status': report['status'], 'archive': str(DEST), 'files': len(files),
    'patch_sha256': candidate['patch_sha256'], 'prior_checksums_verified': verified}, indent=2), flush=True)
