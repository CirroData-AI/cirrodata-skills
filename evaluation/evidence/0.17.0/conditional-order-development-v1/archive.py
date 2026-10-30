from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
DEST = ROOT / 'evaluation/evidence/0.17.0/conditional-order-development-v1'
sys.path.insert(0, str(ROOT))
from tests.test_evidence_git_attributes import inventory_errors


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not DEST.exists()
assert b'Ran 571 tests' in (BASE / 'full-tests.log').read_bytes()
assert b'\nOK\n' in (BASE / 'full-tests.log').read_bytes()
inventories = sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'))
assert not inventory_errors(ROOT, inventories)
old_entries = sum(len(path.read_text().splitlines()) for path in inventories)
run = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')
bindings = {'localization-review/approved-review.json': 'e3f96feb751fbcf139487a0e85ebd3b89d3d74b35f409a2d62474383238e5672',
            'patch-apply/patch-edit-manifest.json': 'fc9c1e5be931fed1b62e93331f0eae6bdafb45c69a0db345aaecf0180bfd7dc9'}
assert all(sha(run / name) == expected for name, expected in bindings.items())
assert not (run / 'candidate').exists() and not (run / 'patch-execution').exists()
assert subprocess.check_output(['git', '-C', str(run.parents[2] / 'doris41'), 'status', '--porcelain']) == b''
DEST.mkdir()
for path in BASE.iterdir():
    if path.is_file():
        shutil.copy2(path, DEST / path.name)
for name in ('cirrodata_skills/reviewed_assertions.py', 'tests/test_golden_order.py',
             'tests/test_v017_review_bridge.py', 'scripts/candidate_quality_gate.py',
             'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md'):
    target = DEST / 'source-snapshot' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / name, target)
for name in ('localization-current.json', 'localization-non-regression.json',
             'index-ranking-current.json', 'clue-impact-current.json'):
    target = DEST / 'checks' / name
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(ROOT / '.generated/evaluation' / name, target)
jar = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar')
save(DEST / 'review-report.json', {'status': 'conditional_order_guard_development_pass',
    'date': '2026-10-30', 'engineering_tests': 571, 'targeted_tests': 18,
    'native_stub_cases': 4, 'sql_executed': False, 'doris_services_started': False,
    'native_framework_jar': str(jar), 'native_framework_jar_sha256': sha(jar),
    'producer': '2026-10-30-v2.9-conditional-golden-order',
    'old_checksum_entries_verified': old_entries, 'old_inventories_verified': len(inventories),
    'v6_approval_and_manifest_unchanged': bindings, 'candidate_generated': False,
    'executor_approved': False, 'project_committed': False, 'pushed': False,
    'clean_commit_acceptance': False, 'runtime_verified': False, 'held_out_claim': False,
    'limit': 'Bounded static literal-call checks, not arbitrary Groovy execution proof; conditional/dynamic dispatch is rejected conservatively.'})
files = {p.relative_to(DEST).as_posix(): sha(p) for p in sorted(DEST.rglob('*')) if p.is_file()}
save(DEST / 'manifest.json', {'status': 'conditional_order_guard_development_pass', 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {path}\n' for path, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_entries,
                  'engineering_tests': 571}, indent=2))
