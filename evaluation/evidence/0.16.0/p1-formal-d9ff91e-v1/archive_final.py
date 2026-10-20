from pathlib import Path
import hashlib
import json
import shutil
import subprocess

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
PRIMARY = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
OUTPUT = PRIMARY / 'evaluation/evidence/0.16.0/p1-formal-d9ff91e-v1'
assert not OUTPUT.exists()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
assert subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain=v1']) == b''
proof = json.loads((BASE / 'clean-consumer-proof.json').read_text())
audit = json.loads((BASE / 'plan-audit.json').read_text())
finding = json.loads((BASE / 'archive-membership-finding.json').read_text())
assert proof['control_clean_before_after'] and not audit['all_original_plan_items_closed']
assert sha(PRIMARY / 'docs/v0.16.0-development-plan.md') == audit['original_plan_sha256']
assert len(finding['missing_members']) == 6 and not finding['hash_mismatches']
for member in finding['missing_members']:
    assert sha(PRIMARY / member['path']) == member['sha256']
for name, count in (('clean-engineering-gates.log', 495), ('archive-repair-development-gates.log', 499)):
    log = (BASE / name).read_text()
    assert f'Ran {count} tests' in log and '\nOK\n' in log
OUTPUT.mkdir()
for name in ('consumer', 'branch-recheck', 'branch-recheck-fresh41'):
    shutil.copytree(BASE / name, OUTPUT / name)
shutil.copytree(BASE / 'fresh41-workspace/inputs', OUTPUT / 'fresh41-frozen-inputs')
for name in ('run_clean_consumer.py', 'adapted_replay_p1.py', 'recheck_branches.py',
             'recheck_fresh41.py', 'check_archive_members.py', 'audit_plan.py',
             'clean-consumer-proof.json', 'plan-audit.json', 'archive-membership-finding.json',
             'consumer-command.log', 'branch-recheck.log', 'branch-recheck-fresh41.log',
             'clean-engineering-gates.log', 'evidence-guard-targeted.log',
             'archive-repair-development-gates.log'):
    shutil.copy2(BASE / name, OUTPUT / name)
cohort = OUTPUT / 'cohort'
cohort.mkdir()
for name in ('localization-current.json', 'localization-non-regression.json', 'index-ranking-current.json'):
    shutil.copy2(CONTROL / '.generated/evaluation' / name, cohort / name)
shutil.copytree(CONTROL / '.generated/evaluation/current-predictions', cohort / 'current-predictions')
repair = OUTPUT / 'reviewed-repair'
repair.mkdir()
shutil.copy2(PRIMARY / '.gitignore', repair / '.gitignore')
shutil.copy2(PRIMARY / 'tests/test_evidence_git_attributes.py', repair / 'test_evidence_git_attributes.py')
manifest = {
    'authoritative': False, 'purpose': 'formal_P1_clean_consumer_and_original_plan_audit',
    'control_commit': proof['control_commit'], 'consumer_control_source_dirty': False,
    'consumer_control_clean_before_after': True, 'consumer_tests_passed': 495,
    'primary_archive_repair_source_dirty': True, 'archive_repair_tests_passed': 499,
    'repair_committed': False, 'original_plan_modified_or_deferred': False,
    'P1_clean_consumer': 'passed', 'original_plan_all_items_closed': False,
    'remaining': ['P0.2 four-way clue-impact comparison',
                  'Commit six original omitted archive members and verify a clean checkout'],
    'prior_archive_missing_members': 6, 'all_six_original_bytes_match_old_SHA': True,
    'old_inventory_or_artifact_bytes_modified': False,
    'three_branch_investigation_reports_verified': 5, 'dirty_4_1_rejections_preserved': 3,
    'historical_runtime_not_reexecuted_or_rebound': True, 'fresh_runtime_execution': False,
    'Doris_source_patches_applied': False, 'original_dirty_Doris_repo_reset': False,
    'first_frozen_community_predictions_regenerated': False,
    'development_cohort_current_predictions_regenerated': True,
    'candidate_input': False, 'evaluator_labels_copied': False,
    'independent_held_out': False, 'version_bump': False, 'release_authorized': False,
}
(OUTPUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
shutil.copy2(Path(__file__), OUTPUT / Path(__file__).name)
(OUTPUT / 'SHA256SUMS').write_text(''.join(
    sha(path) + '  ' + path.relative_to(OUTPUT).as_posix() + '\n'
    for path in sorted(OUTPUT.rglob('*')) if path.is_file()
))
print(OUTPUT)
