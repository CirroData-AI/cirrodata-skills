"""Local packaging verification with an already compliant installed backend.

The first isolated-build DNS failure is retained. This is not a release,
readiness approval, dependency downgrade or change to product build settings.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = 'facd795f7f22880aa286513f2e031422f79dbfd3'
def clean():
    assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip() == commit
    assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
clean()
environment = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PIP_DISABLE_PIP_VERSION_CHECK': '1', 'PIP_NO_INDEX': '1'}
backend = subprocess.check_output(['python3', '-c', 'import json,sys,setuptools;print(json.dumps({"python":sys.version,"setuptools":setuptools.__version__}))'],
    cwd=root, env=environment).decode().strip()
assert int(json.loads(backend)['setuptools'].split('.')[0]) >= 68
package = base / 'package'
smoke = base / 'installed-smoke'
assert not smoke.exists()
wheel = package / 'cirrodata_skills-0.17.0-py3-none-any.whl'
manifest, archive, checksums = package / 'release-manifest.json', package / 'cirrodata-skills-0.17.0-release.tar.gz', package / 'release-checksums.txt'
commands = [
    ['python3', '-m', 'pip', 'wheel', '--no-deps', '--no-build-isolation', '--wheel-dir', str(package), str(root)],
    [sys.executable, 'scripts/build_release_manifest.py', '--wheel', str(wheel), '--output', str(manifest)],
    [sys.executable, 'scripts/validate_release_bundle.py', '--wheel', str(wheel), '--manifest', str(manifest)],
    [sys.executable, 'scripts/smoke_installed_release.py', '--wheel', str(wheel), '--work-dir', str(smoke), '--python', sys.executable],
    [sys.executable, 'scripts/release_archive.py', 'build', '--wheel', str(wheel), '--manifest', str(manifest),
        '--archive', str(archive), '--checksums', str(checksums), '--root', str(root)],
    [sys.executable, 'scripts/release_archive.py', 'validate', '--wheel', str(wheel), '--manifest', str(manifest),
        '--archive', str(archive), '--checksums', str(checksums), '--root', str(root)],
]
results = []
for number, args in enumerate(commands, 1):
    log = base / ('offline-package-step-' + str(number) + '.log')
    with log.open('xb') as handle:
        result = subprocess.run(args, cwd=root, env=environment, stdout=handle, stderr=subprocess.STDOUT)
    results.append({'args': args, 'returncode': result.returncode, 'log': str(log)})
    print(number, result.returncode, flush=True)
    if result.returncode:
        break
clean()
with (base / 'offline-package-smoke.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'control_clean_before_and_after': True,
        'classification': 'local_offline_packaging_verification_not_release_readiness',
        'first_attempt': 'isolated_build_environment_blocked_pypi_dns_preserved',
        'offline_backend': json.loads(backend), 'requirements_unchanged': True, 'commands': results,
        'status': 'passed' if len(results) == 6 and all(r['returncode'] == 0 for r in results) else 'blocked',
        'release_ready': False, 'runtime_doris_executed': False, 'new_human_approvals': 0}, indent=2) + '\n')
raise SystemExit(0 if len(results) == 6 and all(r['returncode'] == 0 for r in results) else 1)
