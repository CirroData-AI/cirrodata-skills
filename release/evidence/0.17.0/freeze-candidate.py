from pathlib import Path
import json
import os
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
DIST = BASE / 'binding-candidate-3239a2f'
assert not DIST.exists()
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
assert subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip() == '3239a2f880074af06c35605642d41a847d92b7d1'
command = ['make', 'release-manifest', f'PYTHON={sys.executable}', f'RELEASE_BUILD_PYTHON={sys.executable}', f'RELEASE_DIST_DIR={DIST}']
with (BASE / 'freeze-candidate.log').open('xb') as stream:
    result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0, 'retain freeze failure'
manifest = json.loads((DIST / 'release-manifest.json').read_bytes())
assert manifest['source_dirty'] is False and manifest['source_commit'] == '3239a2f880074af06c35605642d41a847d92b7d1'
assert manifest['product_version'] == '0.17.0'
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
print(json.dumps({'approval_candidate': manifest['approval_candidate'],
                  'approval_candidate_sha256': manifest['approval_candidate_sha256']}, indent=2), flush=True)
