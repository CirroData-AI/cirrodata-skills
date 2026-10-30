from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz')
DEST = ROOT / 'evaluation/evidence/0.17.0/golden-order-v6-development-v1'
assert not DEST.exists()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


old_count = 0
for sums in (ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'):
    for line in sums.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(sums.parent / relative) == expected, str(sums.parent / relative)
        old_count += 1
v5_report = json.loads(Path('/private/tmp/cirrodata-v017-followup.f54BVy/v5-executor-apply-evidence/execution-after-apply/patch-execution-report.json').read_bytes())
v5_repo = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
for item in v5_report['after']:
    assert sha(v5_repo / item['path']) == item['sha256']
report = json.loads((BASE / 'v6-review-report.json').read_bytes())
assert not report['formal_clean_commit_acceptance']
assert not report['candidate_generated'] and not report['approval_transferred']
assert b'Ran 568 tests' in (BASE / 'full-tests.log').read_bytes()
assert b'\nOK\n' in (BASE / 'full-tests.log').read_bytes()
DEST.mkdir()
for name in ('full-tests.log', 'cohort.log', 'non-regression.log', 'gates.log',
             'development-product-sha256.json', 'v5-negative-control.json', 'v6-review-report.json'):
    shutil.copy2(BASE / name, DEST / name)
for path in BASE.glob('v6-*.log'):
    shutil.copy2(path, DEST / path.name)
shutil.copytree(BASE / 'replay/runs', DEST / 'replay/runs')
shutil.copytree(BASE / 'replay/inputs', DEST / 'replay/inputs')
(DEST / 'replay/repo-index').mkdir()
shutil.copy2(BASE / 'replay/repo-index/summary.json', DEST / 'replay/repo-index/summary.json')
shutil.copytree(BASE / 'native-order-controls', DEST / 'native-order-controls')
for name in ('v017_v6_prepare.py', 'v017_golden_order_native.groovy',
             'v017_golden_native_controls.py', 'v017_archive_v6.py'):
    shutil.copy2(Path('/private/tmp') / name, DEST / name)
sources = ('cirrodata_skills/reviewed_assertions.py', 'scripts/candidate_quality_gate.py',
           'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md', 'tests/test_golden_order.py',
           'tests/test_v017_review_bridge.py', 'CHANGELOG.md', 'docs/v0.17.0-reviewed-manifest-bridge.md')
for relative in sources:
    target = DEST / 'source-snapshot' / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / relative, target)
for name in ('localization-current.json', 'localization-non-regression.json',
             'index-ranking-current.json', 'clue-impact-current.json'):
    target = DEST / 'checks' / name
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(ROOT / '.generated/evaluation' / name, target)
save(DEST / 'authorization.json', {
    'user_request': '继续修正 Skills 通用 golden 顺序校验，并另建 v6？保留 v5 失败，新候选仍需重新审查及 Executor 审批。',
    'scope': 'generic Skills guard and tests; fresh review-pending v6 only',
    'v6_semantic_approval_granted': False, 'executor_approval_granted': False,
    'commit_push_version_release_authorized': False})
save(DEST / 'archive-note.json', {'status': 'development_v6_review_pending',
    'formal_clean_commit_acceptance': False, 'old_checksum_entries_verified': old_count,
    'v5_applied_source_and_tests_match_executor_after': True,
    'native_static_controls': 4, 'engineering_tests': 568,
    'new_candidate_generated': False, 'approval_transferred': False,
    'runtime_sql_executed': False, 'services_started': False,
    'historical_patch_or_v5_candidate_as_v6_input': False,
    'index': 'rebuilt for new clean exact-baseline checkout; only summary archived, content hashes bound therein',
    'paths': 'Audit snapshot retains original absolute paths; not a relocated executable run',
    'release_ready_claim': False, 'held_out_claim': False})
files = {p.relative_to(DEST).as_posix(): sha(p) for p in sorted(DEST.rglob('*')) if p.is_file()}
save(DEST / 'manifest.json', {'status': 'development_v6_review_pending', 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {relative}\n' for relative, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksums': len(files), 'old_checksums_verified': old_count,
                  'review_token': report['review_token']}, indent=2))
