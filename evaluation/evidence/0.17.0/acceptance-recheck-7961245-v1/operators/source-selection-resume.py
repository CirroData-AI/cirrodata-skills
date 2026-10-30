"""Resume read-only source selection after a missing operator import path."""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import sys

BASE = Path(__file__).resolve().parent
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
CONTROL = Path('/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/control')
OUT = BASE / 'repository-rechecks'
sys.path.insert(0, str(CONTROL))
prepared = [
    ('branch-3.1', BASE / 'branch-3.1-source', '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'),
    ('branch-4.0', BASE / 'branch-4.0-source', 'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36'),
    ('branch-4.1', BASE / 'branch-4.1-source', '5dbec55b399c2c4323f565bb2c6745cacb574416'),
]
indexes = {'branch-3.1': BASE / 'nine-case-replay/repo-index',
           'branch-4.0': BASE / 'branch-4.0-index', 'branch-4.1': BASE / 'branch-4.1-index'}

def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

with (OUT / 'source-selection-preparation-failure.json').open('x') as stream:
    json.dump({'status': 'operator_import_path_missing', 'stage': 'after nine-case replay and all indexes completed, before any selection rows',
        'exception': "ModuleNotFoundError: No module named scripts; fallback No module named artifact_metadata",
        'correction': 'Add the exact clean CONTROL root to this operator process sys.path; no product/source/index changes.',
        'original_operator_sha256': sha(BASE / 'repository-rechecks.py')}, stream, indent=2)
    stream.write('\n')
comparison = json.loads((OUT / 'nine-case-comparison.json').read_bytes())
assert comparison['status'] == 'passed' and not comparison['errors']
for branch, repo, baseline in prepared:
    assert git(repo, 'rev-parse', 'HEAD') == baseline and not git(repo, 'status', '--porcelain')
source = (BASE / 'repository-rechecks.py').read_text()
start = source.index("spec = importlib.util.spec_from_file_location('acceptance_context_pack'")
exec(compile(source[start:], str(BASE / 'repository-rechecks.py') + ':selection-resume', 'exec'))
