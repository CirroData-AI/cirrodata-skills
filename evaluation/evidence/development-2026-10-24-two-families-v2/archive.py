from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
out = root / 'evaluation/evidence/development-2026-10-24-two-families-v2'
assert not out.exists()
comparison = json.loads((base / 'comparison.json').read_text())
assert comparison['status'] == 'development_comparison_uncommitted'
assert comparison['control_plane']['worktree_clean'] is False
assert len(comparison['cases']) == 2 and comparison['v1_archive_unchanged']
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for relative, digest in comparison['source_files'].items():
    assert sha(root / relative) == digest
out.mkdir()
def copy(source, relative):
    dest = out / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
for source in sorted(base.iterdir()):
    if source.is_file():
        copy(source, source.name)
for section in ('inputs', 'runs'):
    for path in sorted((base / 'replay' / section).rglob('*')):
        if path.is_file():
            copy(path, 'replay/' + section + '/' + path.relative_to(base / 'replay' / section).as_posix())
copy(base / 'replay/repo-index/summary.json', 'replay/repo-index/summary.json')
for relative in comparison['source_files']:
    copy(root / relative, 'source-snapshot/' + relative)
for original, name in ((Path('/private/tmp/cirrodata-generalization-v2-tests.log'), 'prearchive-545-tests.log'),
                       (Path('/private/tmp/cirrodata-generalization-v2-gates.log'), 'engineering-gates.log'),
                       (root / '.generated/evaluation/localization-non-regression.json', 'existing-cohort-report.json'),
                       (root / '.generated/evaluation/index-ranking-current.json', 'index-ranking-report.json'),
                       (root / '.generated/evaluation/clue-impact-current.json', 'clue-impact-report.json')):
    copy(original, name)
assert 'Ran 545 tests' in (out / 'prearchive-545-tests.log').read_text()
v1 = root / 'evaluation/evidence/development-2026-10-24-two-families-v1'
assert comparison['v1_file_hashes'] == {p.relative_to(v1).as_posix(): sha(p) for p in v1.rglob('*') if p.is_file()}
members = sorted(p for p in out.rglob('*') if p.is_file())
(out / 'SHA256SUMS').write_text(''.join(sha(p) + '  ' + p.relative_to(out).as_posix() + '\n' for p in members))
print(json.dumps({'archive': str(out), 'members': len(members), 'v1_unchanged': True}, indent=2))
