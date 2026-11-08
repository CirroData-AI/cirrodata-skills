"""Read-only evaluator orchestration around an explicit, unmodified clean control."""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


COMPARISON = '5d18efb224fcf1652fc15809dafbe90a014e0886'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(control, expected):
    if (subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() != expected
            or subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])):
        raise ValueError('exact clean control required')


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def run(root, expected, phase, repositories, comparison=COMPARISON, comparison_archive='clean-5d18efb-v1'):
    control = root / 'control'
    clean(control, expected)
    for baseline, repo in repositories.items():
        clean(repo, baseline)
    env = {k: v for k, v in os.environ.items() if k not in ('RUN_ID', 'RUN_MANIFEST', 'RUN_DIR', 'CIRRODATA_WORKSPACE')}
    env.update(PYTHONPATH=str(control), CIRRODATA_SKILLS_ROOT=str(control), PYTHONDONTWRITEBYTECODE='1')
    receipt = {'control_commit': expected, 'control_worktree_clean': True, 'phase': phase,
        'comparison_commit': comparison, 'adapter_sha256': sha(Path(__file__)),
        'repositories': {k: str(v) for k, v in repositories.items()},
        'product_sources_modified': False, 'runtime_executed': False,
        'held_out_claim': False, 'automatic_mutation_authorized': False}
    if phase in ('investigation', 'recovery', 'non-regression'):
        comparison_root = control / 'evaluation/evidence/0.18.0' / comparison_archive
        if Path(comparison_archive).name != comparison_archive or json.loads(
                (comparison_root / 'acceptance.json').read_bytes())['control_commit'] != comparison:
            raise ValueError('exact comparison archive/commit required')
        sys.path.insert(0, str(control))
        source = control / 'evaluation/operators/replay_v018_exact_control.py'
        spec = importlib.util.spec_from_file_location('bound_exact', source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        receipt.update(source=str(source.relative_to(control)), source_sha256=sha(source),
            configuration_overrides={'COMPARISON': {'old': module.COMPARISON, 'new': comparison},
                'COMPARISON_ARCHIVE': {'old': module.COMPARISON_ARCHIVE, 'new': comparison_archive}})
        write(root / (phase + '-adapter.json'), receipt)
        module.COMPARISON = comparison
        module.COMPARISON_ARCHIVE = comparison_archive
        module.run(root, expected, phase, repositories)
    elif phase == 'semantic-assets':
        archive = control / 'evaluation/evidence/0.18.0/clean-5d18efb-v1'
        source = archive / 'orchestration/semantic_supplement.py'
        inventory = json.loads((archive / 'inventory.json').read_bytes())
        row = next(r for r in inventory['files'] if r['path'] == str(source.relative_to(archive)))
        if sha(source) != row['sha256'] or source.stat().st_size != row['size_bytes']:
            raise ValueError('sealed semantic orchestrator drift')
        code = source.read_text()
        old = "EXPECTED = '" + COMPARISON + "'"
        if code.count(old) != 1:
            raise ValueError('ambiguous semantic adapter')
        target = root / 'semantic_supplement.py'
        with target.open('x') as handle:
            handle.write(code.replace(old, "EXPECTED = '" + expected + "'"))
        receipt.update(source=str(source.relative_to(control)), source_sha256=sha(source),
            generated=str(target.relative_to(root)), generated_sha256=sha(target),
            literal_adapter=[{'old': old, 'new': "EXPECTED = '" + expected + "'", 'count': 1}])
        with (root / 'semantic-assets-launcher.log').open('xb') as handle:
            result = subprocess.run([sys.executable, '-B', str(target)], cwd=control, env=env,
                                    stdout=handle, stderr=subprocess.STDOUT)
        receipt['returncode'] = result.returncode
        write(root / 'semantic-assets-adapter.json', receipt)
        if result.returncode:
            raise RuntimeError('semantic replay failed; raw output retained')
    elif phase == 'engineering':
        commands = [
            ('engineering-tests.log', ['make', 'test', 'PYTHON=' + sys.executable]),
            ('engineering-gates.log', ['make', 'validate-skills', 'validate-script-versions',
                'validate-localization-debt', 'validate-release-state', 'evaluate-localization-baseline',
                'validate-no-repo', 'PYTHON=' + sys.executable,
                'LOCALIZATION_EVAL_REPORT=' + str(root / 'localization-baseline.json'),
                'RUN_DIR=' + str(root / 'no-repo'), 'RUN_ID=bound-clean-readonly',
                'VALIDATION_REPORT=' + str(root / 'no-repo/validation-report.md')])]
        receipt['commands'] = []
        for log, args in commands:
            with (root / log).open('xb') as handle:
                result = subprocess.run(args, cwd=control, env=env, stdout=handle, stderr=subprocess.STDOUT)
            receipt['commands'].append({'args': args, 'log': log, 'sha256': sha(root / log), 'returncode': result.returncode})
            if result.returncode:
                write(root / 'engineering-adapter.json', receipt)
                raise RuntimeError('engineering check failed; original log retained')
        parsed = []
        for directory in ('cirrodata_skills', 'scripts', 'tests'):
            for path in sorted((control / directory).glob('*.py')):
                ast.parse(path.read_bytes(), filename=str(path))
                parsed.append(str(path.relative_to(control)))
        receipt['ast_parsed'] = parsed
        receipt['evaluation_archives_not_compiled'] = True
        write(root / 'engineering-adapter.json', receipt)
    clean(control, expected)
    for baseline, repo in repositories.items():
        clean(repo, baseline)
    print(phase + ' passed', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--expected', required=True)
    parser.add_argument('--phase', choices=['investigation', 'recovery', 'non-regression', 'semantic-assets', 'engineering'], required=True)
    parser.add_argument('--repo', action='append', required=True)
    parser.add_argument('--comparison', default=COMPARISON)
    parser.add_argument('--comparison-archive', default='clean-5d18efb-v1')
    args = parser.parse_args()
    repos = {k: Path(v) for k, v in (item.split('=', 1) for item in args.repo)}
    run(args.root.resolve(), args.expected, args.phase, repos, args.comparison, args.comparison_archive)
