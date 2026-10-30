from pathlib import Path
import hashlib
import json
import shutil
import subprocess

OUT = Path('/private/tmp/cirrodata-v017-followup.f54BVy/v5-runtime-validation')
SOURCE = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/native-output')
RUNTIME = OUT / 'runtime'
assert not RUNTIME.exists()
RUNTIME.mkdir()
commands = []
for component, directories in [('fe', ['bin', 'lib', 'plugins', 'webroot', 'mysql_ssl_default_certificate']),
                               ('be', ['bin', 'lib', 'plugins', 'dict', 'www'])]:
    target = RUNTIME / component
    target.mkdir()
    for name in directories:
        command = ['/bin/cp', '-cR', str(SOURCE / component / name), str(target / name)]
        commands.append(command)
        result = subprocess.run(command, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
    shutil.copytree(SOURCE / component / 'conf', target / 'conf',
                    ignore=shutil.ignore_patterns('fe.conf', 'be.conf'))
    (target / 'log').mkdir()
    (target / ('doris-meta' if component == 'fe' else 'storage')).mkdir()
(OUT / 'runtime-copy-proof.json').write_text(json.dumps({'method': 'APFS copy-on-write clone of baseline install artifacts; fresh metadata, storage, logs and configs; no old runtime reused',
    'runtime': str(RUNTIME), 'commands': commands}, indent=2) + '\n')
print(RUNTIME, flush=True)
