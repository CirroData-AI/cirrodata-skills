"""Run the existing committed twenty-input replay operator on exact sources."""
import json
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip()
assert commit == '8e6f4549e37719a852805dd6321723126883c3d9'
args = [sys.executable, '-B', str(root / 'evaluation/evidence/0.18.0/clean-429e9c1-retrieval-v2/investigation/operator.py'),
        '--control', str(root), '--commit', commit, '--output', str(base / 'investigation')]
bindings = [
 ('7f5ba43de6c7f148e1dacdb7cb838394d2ec1537', '/private/tmp/v018-protocol-build.Q96p9J/doris31', '/private/tmp/v018-final-clean.iFa2g6/investigation/index-7f5ba43'),
 ('5dbec55b399c2c4323f565bb2c6745cacb574416', '/private/tmp/v018-protocol-build.Q96p9J/doris41', '/private/tmp/v018-final-clean.iFa2g6/investigation/index-5dbec55'),
 ('bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36', '/private/tmp/v018-retrieval-clean.QQXOfu/doris40', '/private/tmp/v018-retrieval-clean.QQXOfu/non-regression-repaired/index-branch-4.0'),
 ('e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c', '/private/tmp/v018-domain-sources.bsqUS5/doris403', '/private/tmp/v018-final-clean.iFa2g6/extensions/index-e909629'),
 ('4a9956e0a9355407b0388001b1f1d7c70ea22cd0', '/private/tmp/v018-domain-sources.bsqUS5/doris_master_reported', '/private/tmp/v018-final-clean.iFa2g6/extensions/index-4a9956e'),
 ('0c29961f45ee976ef61c6a5dfe7b38b40a6ec131', '/private/tmp/v018-storage-source-0c29961', '/private/tmp/v018-final-clean.iFa2g6/extensions/index-0c29961'),
]
for sha, repo, index in bindings:
    args.extend(['--repo', sha + '=' + repo, '--index', sha + '=' + index])
with (base / 'launch-arguments.json').open('x') as handle:
    handle.write(json.dumps(args, indent=2) + '\n')
raise SystemExit(subprocess.call(args))
