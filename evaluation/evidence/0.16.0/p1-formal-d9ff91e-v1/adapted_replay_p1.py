"""Replay two archived problem families; no new eligibility or runtime approval."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tarfile

ROOT = Path('/private/tmp/cirrodata-v016-p1-clean.dAW550/control')
BASE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
WORK = BASE / 'workspace'
SOURCE = ROOT / 'evaluation/evidence/0.15.0/held-out-screening-v2'
manifest = json.loads((SOURCE / 'manifest.json').read_text())
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
source_hashes = {name: sha((ROOT / name).read_bytes()) for name in (
    'cirrodata_skills/evaluation_registry.py', 'cirrodata_skills/cli.py',
    'schemas/evaluation-admission-review.schema.json', 'schemas/evaluation-receipt.schema.json',
    'scripts/validate_artifact_contract.py')}
assert sha((SOURCE / 'evidence.tar.gz').read_bytes()) == manifest['archive_sha256']
inventory = {item['path']: item for item in manifest['archive_inventory']}
with tarfile.open(SOURCE / 'evidence.tar.gz', 'r:gz') as archive:
    files = {}
    for name, item in inventory.items():
        member = archive.getmember(name)
        assert member.isfile()
        raw = archive.extractfile(member).read()
        assert len(raw) == item['bytes'] and sha(raw) == item['sha256']
        files[name] = raw
cases = ['prospective-66936-v1', 'prospective-68222-v1']
original = {}
for case in cases:
    directory = WORK / 'evaluation/cases' / case
    directory.mkdir(parents=True)
    for name in ('input.json', 'prediction.json'):
        raw = files[f'registry/evaluation/cases/{case}/{name}']
        (directory / name).write_bytes(raw)
        original[f'{case}/{name}'] = sha(raw)
requests = BASE / 'requests'
requests.mkdir()
for name in ('screening-decisions.json', '66936-comments-pages.json', '68222-comments-pages.json'):
    (requests / name).write_bytes(files[name])
def cli(*args):
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', 'evaluation', *args],
                            cwd=ROOT, text=True, capture_output=True)
    return result
def summary(name):
    result = cli('summary', '--workspace', str(WORK))
    assert result.returncode == 0, result.stderr
    (BASE / name).write_text(result.stdout)
    return json.loads(result.stdout)
before = summary('summary-before.json')
assert before['by_role'] == {'admission_pending': {'cases': 2, 'families': 2}}
results = []
for case in cases:
    issue = case.split('-')[1]
    directory = WORK / 'evaluation/cases' / case
    evidence_names = ('screening-decisions.json', f'{issue}-comments-pages.json')
    value = {
        'schema_version': 'cirrodata.evaluation-admission-review/v1', 'case_id': case,
        'input_receipt_sha256': sha((directory / 'input.json').read_bytes()),
        'first_result_receipt_sha256': sha((directory / 'prediction.json').read_bytes()),
        'previous_review_receipt_sha256': None,
        'exposure': 'public_solution', 'reproduction_ready': True,
        'version_applicability': 'unknown', 'reviewer': 'Codex archived-screening consumer replay',
        'rationale': 'Replay the existing archived public-solution exclusion only. Exact-baseline runtime applicability remains unverified; no new human eligibility approval, label or held-out claim.',
        'evidence': [{'path': name, 'sha256': sha((requests / name).read_bytes())} for name in evidence_names],
    }
    request = requests / f'{case}-review-1.json'
    request.write_text(json.dumps(value, indent=2) + '\n')
    first = cli('review-admission', '--workspace', str(WORK), '--case-id', case, '--review', str(request))
    assert first.returncode == 0, first.stderr
    (BASE / f'{case}-append-1.json').write_text(first.stdout)
    first_review = directory / 'admission-reviews/000001.json'
    first_review_hash = sha(first_review.read_bytes())
    stale = cli('review-admission', '--workspace', str(WORK), '--case-id', case, '--review', str(request))
    assert stale.returncode == 2 and 'parent mismatch' in stale.stderr
    (BASE / f'{case}-stale-rejection.log').write_text(stale.stderr)
    value['previous_review_receipt_sha256'] = first_review_hash
    value['rationale'] = 'Second append-only audit of the same archived exclusion. Baseline applicability remains unknown, not promoted by public contamination review.'
    second_request = requests / f'{case}-review-2.json'
    second_request.write_text(json.dumps(value, indent=2) + '\n')
    second = cli('review-admission', '--workspace', str(WORK), '--case-id', case, '--review', str(second_request))
    assert second.returncode == 0, second.stderr
    (BASE / f'{case}-append-2.json').write_text(second.stdout)
    value['previous_review_receipt_sha256'] = sha((directory / 'admission-reviews/000002.json').read_bytes())
    value['exposure'] = 'screened_no_public_solution'
    forbidden = requests / f'{case}-forbidden-promotion.json'
    forbidden.write_text(json.dumps(value, indent=2) + '\n')
    denied = cli('review-admission', '--workspace', str(WORK), '--case-id', case, '--review', str(forbidden))
    assert denied.returncode == 2 and 'cannot be reversed' in denied.stderr
    (BASE / f'{case}-promotion-rejection.log').write_text(denied.stderr)
    assert first_review_hash == sha(first_review.read_bytes())
    results.append({'case_id': case, 'reviews': 2, 'stale_parent_rejected': True,
                    'pollution_reversal_rejected': True, 'first_review_unchanged': True})
after = summary('summary-after.json')
assert after['by_role'] == {'historical_qualification': {'cases': 2, 'families': 2}}
assert after['decisions'] == before['decisions'] and after['blockers'] == before['blockers']
assert after['registered_cases'] == before['registered_cases'] == 2
assert after['held_out_acceptance'] == 'not_evaluated'
for case in after['cases']:
    assert case['initial_admission']['exposure'] == 'unknown'
    assert case['effective_admission']['exposure'] == 'public_solution'
    assert case['effective_admission']['version_applicability'] == 'unknown'
    assert case['admission_decision'] == 'excluded_public_or_historical'
    for name in ('input.json', 'prediction.json'):
        assert sha((WORK / 'evaluation/cases' / case['case_id'] / name).read_bytes()) == original[f"{case['case_id']}/{name}"]
report = {
    'authoritative': False, 'source_dirty': False, 'purpose': 'clean_commit_post_freeze_admission_consumer_replay',
    'control_base_commit': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
    'original_archive_sha256': manifest['archive_sha256'], 'original_first_receipts_sha256': original,
    'problem_families': 2, 'cases': results, 'denominator_and_first_outcomes_unchanged': True,
    'evaluator_labels_created_or_read': False, 'predictions_regenerated': False,
    'doris_worktree_accessed_or_modified': False, 'runtime_execution': False,
    'new_human_eligibility_approval': False, 'held_out_acceptance': 'not_evaluated',
    'qualification_promoted': False, 'automatic_mutation_authorized': False,
    'source_files_sha256': source_hashes,
    'notes': ['Prior archived exclusion facts only; not a fresh community screen.',
              'Unknown version applicability remains unknown; exclusion is decisive without claiming runtime compatibility.',
              'This consumer replay is bound to a verified clean control commit; it is not release readiness.']
}
assert all(sha((ROOT / name).read_bytes()) == value for name, value in source_hashes.items())
(BASE / 'replay-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
