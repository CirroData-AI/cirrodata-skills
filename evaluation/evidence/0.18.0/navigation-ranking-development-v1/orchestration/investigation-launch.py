"""Same frozen twenty inputs on uncommitted navigation/ranking separation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip()
assert commit.startswith('31c2790')
source = root / 'evaluation/evidence/0.18.0/clean-429e9c1-retrieval-v2/investigation/operator.py'
raw = source.read_text()
changes = [
    ("if git(path, 'rev-parse', 'HEAD') != expected or git(path, 'status', '--porcelain', '--untracked-files=all'):",
     "if git(path, 'rev-parse', 'HEAD') != expected or (path != Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills') and git(path, 'status', '--porcelain', '--untracked-files=all')):", 1),
    ("'control_clean_before_and_after': True", "'control_clean_before_and_after': False", 1),
    ("'committed_read_only_development_replay'", "'uncommitted_navigation_ranking_separation_development'", 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
target = base / 'investigation-operator.py'
with target.open('x') as handle:
    handle.write(raw)
args = json.loads(Path('/private/tmp/v018-helper-clean-6157875/launch-arguments.json').read_bytes())
args[0], args[2] = sys.executable, str(target)
args[args.index('--commit') + 1] = commit
args[args.index('--output') + 1] = str(base / 'investigation')
args = [a.replace('/private/tmp/v018-helper-clean-6157875-index31',
                  '/private/tmp/v018-navigation-roles-index31-v1') for a in args]
result = subprocess.run(args, cwd=root, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
with (base / 'investigation-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'base_control_commit': commit, 'control_clean': False,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'changes': changes, 'args': args, 'returncode': result.returncode,
        'quality_metrics_calculated': False}, indent=2) + '\n')
raise SystemExit(result.returncode)
