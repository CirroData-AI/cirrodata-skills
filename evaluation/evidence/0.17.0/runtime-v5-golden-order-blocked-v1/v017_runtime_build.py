from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import zipfile

BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
OUT = BASE / 'v5-runtime-validation'
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
ORIGINAL = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/native-output')
OLD_PROOF = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/formal-e07ea9e/runs/v0141-fe-source/test-runtime/test-runtime-preflight.json')
SOURCE = REPO / 'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java'
assert not OUT.exists()
OUT.mkdir()
def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()
def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')
jdk = Path(subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip())
baseline = ORIGINAL / 'fe/lib/doris-fe.jar'
assert sha(baseline) == '686d84118a7ab2330c129bac00013115ec2daabf11f5c2f6474324bf8a99d996'
assert sha(ORIGINAL / 'be/lib/doris_be') == 'e818d6ac5d3a5426a8d2b85a70c3afb26604a83f8b766d6cb737788fadd714b1'
classes = OUT / 'compiled-classes'
classes.mkdir()
command = [str(jdk / 'bin/javac'), '-proc:none', '--release', '17', '-encoding', 'UTF-8',
           '-cp', str(ORIGINAL / 'fe/lib/*'), '-d', str(classes), str(SOURCE)]
with (OUT / '01-javac.log').open('x') as log:
    result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
assert result.returncode == 0, 'incremental compilation failed; retain log'
generated = {str(path.relative_to(classes)): path for path in classes.rglob('*.class')}
assert generated and all(key.startswith('org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic') for key in generated)
candidate = OUT / 'doris-fe-candidate.jar'
with zipfile.ZipFile(baseline) as before, zipfile.ZipFile(candidate, 'w') as after:
    names = set(before.namelist())
    assert set(generated) <= names
    for entry in before.infolist():
        after.writestr(entry, generated[entry.filename].read_bytes() if entry.filename in generated else before.read(entry.filename))
with zipfile.ZipFile(baseline) as before, zipfile.ZipFile(candidate) as after:
    changed = [name for name in before.namelist() if before.read(name) != after.read(name)]
    assert set(changed) == set(generated)
frozen = OUT / 'frozen-test/regression-test'
for relative in ['suites/function_p0/test_substring_index_columns.groovy', 'data/function_p0/test_substring_index_columns.out']:
    target = frozen / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / 'regression-test' / relative, target)
proof = {'status': 'incremental_compile_and_jar_verification_pass', 'method': 'javac --release 17 of approved source against exact baseline dependencies; only generated class bytes replaced in candidate jar, not a full rebuild',
    'baseline_commit': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'source': str(SOURCE), 'source_sha256': sha(SOURCE),
    'baseline_fe_jar_sha256': sha(baseline), 'candidate_fe_jar_sha256': sha(candidate),
    'baseline_be_sha256': sha(ORIGINAL / 'be/lib/doris_be'), 'changed_jar_entries': changed,
    'jdk': str(jdk), 'jdk_version': subprocess.check_output([str(jdk / 'bin/javac'), '-version'], stderr=subprocess.STDOUT).decode(),
    'compile_command': command, 'original_runtime_proof': str(OLD_PROOF), 'original_runtime_proof_sha256': sha(OLD_PROOF),
    'frozen_test_files': {str(path.relative_to(OUT)): sha(path) for path in frozen.rglob('*') if path.is_file()},
    'services_started': False, 'runtime_verified': False}
dump(OUT / 'build-proof.json', proof)
print(json.dumps(proof, indent=2), flush=True)
