from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

temporary = Path(__file__).resolve().parent
role = sys.argv[1]
output = temporary / 'runtime-validation' / role / 'build'
output.mkdir(parents=True, exist_ok=False)
def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()
def run(command, cwd=None):
    print(json.dumps(command), flush=True)
    subprocess.run(command, cwd=cwd, env=environment, check=True)
environment = dict(os.environ)
environment['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
environment['PATH'] = environment['JAVA_HOME'] + '/bin:/opt/homebrew/Homebrew/opt/llvm@20/bin:' + environment.get('PATH', '')
environment['CCACHE_DIR'] = str(output / 'ccache')
started = time.time()
if role == 'be':
    repo = temporary / 'be-baseline'
    baseline_build_repo = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory')
    run_root = temporary / 'be-v4/runs/v016-be-modulo-test-review-v4'
    historical = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/historical-a6d73a0/incremental-build')
    prior_build = json.loads((historical / 'build-proof.json').read_text())
    execution = json.loads((run_root / 'patch-execution/patch-execution-report.json').read_text())
    source = repo / 'be/src/exprs/function/modulo.cpp'
    expected = next(item['sha256'] for item in execution['after'] if item['path'].endswith('modulo.cpp'))
    assert sha(source) == expected and execution['status'] == 'applied'
    inputs = prior_build['original_link_inputs_sha256']
    print('Verifying immutable baseline link inputs:', len(inputs), flush=True)
    for path, expected_hash in inputs.items():
        assert sha(path) == expected_hash, 'baseline build input drift: ' + path
    compile_command = [str(arg).replace(str(historical), str(output)) for arg in prior_build['compile_command']]
    compile_command[-1] = str(source)
    run(compile_command, baseline_build_repo / 'be/build_Release')
    archive = output / 'libExprs.a'
    original_archive = baseline_build_repo / 'be/build_Release/src/exprs/libExprs.a'
    shutil.copy2(original_archive, archive)
    run(['/opt/homebrew/Homebrew/opt/llvm@20/bin/llvm-ar', 'r', str(archive), str(output / 'modulo.cpp.o')])
    link_command = [str(arg).replace(str(historical), str(output)) for arg in prior_build['link_command']]
    run(link_command, baseline_build_repo / 'be/build_Release')
    baseline_binary = baseline_build_repo / 'be/output/lib/doris_be'
    assert sha(baseline_binary) == 'e818d6ac5d3a5426a8d2b85a70c3afb26604a83f8b766d6cb737788fadd714b1'
    for path, expected_hash in inputs.items():
        assert sha(path) == expected_hash, 'baseline input changed during build: ' + path
    report = {'method': 'one-object compile and relink; original exact-baseline archives unchanged',
              'baseline_commit': '5dbec55b399c2c4323f565bb2c6745cacb574416',
              'source_path': str(source), 'source_sha256': sha(source),
              'patch_sha256': execution['patch']['sha256'], 'compile_command': compile_command,
              'link_command': link_command, 'original_link_inputs_sha256': inputs,
              'before_binary': str(baseline_binary), 'before_sha256': sha(baseline_binary),
              'after_binary': str(output / 'doris_be'), 'after_sha256': sha(output / 'doris_be'),
              'original_link_inputs_unchanged': True, 'clean_full_rebuild': False}
elif role == 'fe':
    repo = temporary / 'fe-baseline'
    run_root = temporary / 'fe/runs/v016-fe-nullable-test-review-v4'
    baseline_jar = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/historical/runs/v013-fe-nullable-v5/validation/doris-fe.before.jar')
    dependency_dir = Path('/Users/kingstar158/workspace/doris/doris_4.0_fe_historical/fe/fe-core/target/lib')
    relative = 'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java'
    execution = json.loads((run_root / 'patch-execution/patch-execution-report.json').read_text())
    assert execution['status'] == 'applied'
    assert sha(repo / relative) == next(item['sha256'] for item in execution['after'] if item['path'] == relative)
    dependencies = sorted(path for path in dependency_dir.glob('*.jar') if path.name != 'doris-fe.jar')
    assert dependencies
    classpath = os.pathsep.join(str(path) for path in [baseline_jar, *dependencies])
    baseline_source = subprocess.check_output(['git', '-C', str(repo), 'show', 'f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53:' + relative])
    source_dir = output / 'before-source'
    source_dir.mkdir()
    before_source = source_dir / 'BaseViewInfo.java'
    before_source.write_bytes(baseline_source)
    jar_outputs = {}
    class_hashes = {}
    for phase, source in [('before', before_source), ('after', repo / relative)]:
        classes = output / (phase + '-classes')
        classes.mkdir()
        run([environment['JAVA_HOME'] + '/bin/javac', '-encoding', 'UTF-8', '-source', '17', '-target', '17',
             '-proc:none', '-cp', classpath, '-d', str(classes), str(source)])
        replacements = {path.relative_to(classes).as_posix(): path for path in classes.rglob('*.class')}
        assert replacements and all('/BaseViewInfo' in name for name in replacements)
        target = output / ('doris-fe.' + phase + '.jar')
        with zipfile.ZipFile(baseline_jar) as original, zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as result:
            old_class_names = {name for name in original.namelist() if '/BaseViewInfo' in name and name.endswith('.class')}
            assert old_class_names == set(replacements), (old_class_names, set(replacements))
            for info in original.infolist():
                result.writestr(info, replacements[info.filename].read_bytes() if info.filename in replacements else original.read(info.filename))
        jar_outputs[phase] = {'path': str(target), 'sha256': sha(target)}
        class_hashes[phase] = {name: sha(path) for name, path in replacements.items()}
    report = {'method': 'compile both exact Git baseline and approved current Java source, replace only BaseViewInfo class family in identical baseline jar',
              'baseline_commit': 'f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53',
              'patch_sha256': execution['patch']['sha256'], 'source_path': str(repo / relative),
              'before_source_sha256': hashlib.sha256(baseline_source).hexdigest(), 'source_sha256': sha(repo / relative),
              'baseline_jar': str(baseline_jar), 'baseline_jar_sha256': sha(baseline_jar),
              'dependency_sha256': {str(path): sha(path) for path in dependencies}, 'class_sha256': class_hashes,
              'jars': jar_outputs, 'clean_full_rebuild': False}
else:
    raise ValueError(role)
report.update({'status': 'built', 'elapsed_seconds': time.time() - started,
               'historical_patch_or_prior_candidate_used_as_source': False})
(output / 'build-proof.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': 'built', 'role': role, 'elapsed_seconds': report['elapsed_seconds']}), flush=True)
