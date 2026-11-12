"""Exact-source JVM comparator semantics, not Doris SQL or independent quality."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(repo, baseline, java, jars, output):
    def git(*args):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), *args])
    if git('rev-parse', 'HEAD').decode().strip() != baseline or git('status', '--porcelain').strip():
        raise ValueError('exact clean source baseline required')
    output.mkdir(exist_ok=False)
    source = output / 'source'; source.mkdir()
    entries = []
    for name in ('CloseableIterator', 'ReusableIterator', 'DataUtils', 'OutputUtils'):
        relative = 'regression-test/framework/src/main/groovy/org/apache/doris/regression/util/' + name + '.groovy'
        raw = git('show', baseline + ':' + relative)
        if raw != (repo / relative).read_bytes():
            raise ValueError('source differs from exact Git blob')
        target = source / (name + '.groovy'); target.write_bytes(raw)
        entries.append({'path': relative, 'blob_id': git('rev-parse', baseline + ':' + relative).decode().strip(),
                        'size_bytes': len(raw), 'sha256': sha(target)})
    probe = Path(__file__).with_suffix('.groovy')
    shutil.copyfile(probe, output / 'probe.groovy')
    java_version = subprocess.run([str(java), '-version'], capture_output=True, text=True, check=True)
    command = [str(java), '-cp', ':'.join(str(p) for p in jars), 'groovy.ui.GroovyMain',
               str(output / 'probe.groovy'), str(source)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    (output / 'stdout.log').write_text(result.stdout)
    (output / 'stderr.log').write_text(result.stderr)
    passed = [line.split('\t')[1] for line in result.stdout.splitlines() if line.startswith('COMPARATOR_PROBE\t')]
    report = {'classification': 'exact_source_comparator_semantics_not_doris_runtime',
        'baseline_commit': baseline, 'source_blobs': entries, 'command': command,
        'java_version': java_version.stderr + java_version.stdout,
        'dependencies': [{'path': str(path), 'sha256': sha(path)} for path in jars],
        'operator_sha256': sha(Path(__file__)), 'probe_sha256': sha(probe),
        'exit_code': result.returncode, 'passed_checks': passed,
        'status': 'passed' if result.returncode == 0 and len(passed) == 16 else 'failed',
        'doris_sql_executed': False, 'framework_deployment_verified': False,
        'independent_review': False, 'required_test_authority': False, 'allowed_files': []}
    (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    if git('status', '--porcelain').strip():
        raise ValueError('source changed during comparator execution')
    if report['status'] != 'passed':
        raise ValueError('comparator probe failed; preserve logs and exact source')
    print('EXACT_SOURCE_COMPARATOR_CHECKS_PASSED', len(passed))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--baseline', required=True)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--jar', type=Path, action='append', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    execute(args.repo, args.baseline, args.java, args.jar, args.output)
