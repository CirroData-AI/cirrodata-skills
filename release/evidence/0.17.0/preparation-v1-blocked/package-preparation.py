from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
DIST = BASE / 'package-9997ca5'
assert not DIST.exists()
env = dict(os.environ)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
env['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
assert subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip() == '9997ca5c71e5d45a58f72e1352936ad96fbe396b'
command = ['make', 'release-package', f'PYTHON={sys.executable}', f'RELEASE_BUILD_PYTHON={sys.executable}',
           f'RELEASE_DIST_DIR={DIST}', f'RELEASE_SMOKE_DIR={BASE / "smoke-preparation-9997ca5"}']
with (BASE / 'package-preparation.log').open('xb') as stream:
    result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
report = {'returncode': result.returncode, 'command': command, 'source_commit': '9997ca5c71e5d45a58f72e1352936ad96fbe396b',
    'completed_at': datetime.now(timezone.utc).isoformat(), 'python': sys.version, 'java_home': env['JAVA_HOME'],
    'dist': str(DIST), 'pushed': False, 'release_authorized': False}
if result.returncode == 0:
    manifest = json.loads((DIST / 'release-manifest.json').read_bytes())
    assert manifest['source_commit'] == report['source_commit'] and manifest['source_dirty'] is False
    assert manifest['product_version'] == '0.17.0'
    assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
    report['artifacts'] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in DIST.iterdir() if path.is_file()}
(BASE / 'package-preparation-result.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2), flush=True)
raise SystemExit(result.returncode)
