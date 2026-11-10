"""Fresh clean-control nine-case replay and original six selection comparisons."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
out = base / 'non-regression'; out.mkdir(exist_ok=False)
source = Path('/private/tmp/v018-retrieval-clean.QQXOfu/non-regression/replay.py')
raw = source.read_text()
changes = [
    ('/private/tmp/v018-retrieval-clean.QQXOfu/control', str(root), 1),
    ('/private/tmp/v018-clean-758b02e.t399O5/doris40', '/private/tmp/v018-retrieval-clean.QQXOfu/doris40', 1),
    (" index=BASE/('index-'+branch)", " index=BASE.parent/('index-'+branch)", 1),
    (' build_index(repo,index,512,False,[],True)',
     " from cirrodata_skills.index_binding import validate_index\n validate_index(repo,index,baseline)", 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
target = out / 'replay.py'
with target.open('x') as handle:
    handle.write(raw)
result = subprocess.run([sys.executable, '-B', str(target), 'facd795f7f22880aa286513f2e031422f79dbfd3'],
    cwd=root, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
with (out / 'adaptation.json').open('x') as handle:
    handle.write(json.dumps({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'changes': changes,
        'returncode': result.returncode,
        'index_policy': 'newly_rebuilt_after_clean_commit_not_development_index_reuse'}, indent=2) + '\n')
raise SystemExit(result.returncode)
