"""S4 exact-candidate verification only; no product edits or label access."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


parser = argparse.ArgumentParser()
parser.add_argument('phase', choices=['recovery', 'nonregression', 'package', 'ci', 'validation'])
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
ARCHIVE = Path(__file__).resolve().parent
REPO = ARCHIVE.parents[2]
protocol = json.loads((ARCHIVE / 'protocol.json').read_text())
CONTROL = Path(protocol['candidate']['control'])
EXPECTED = protocol['candidate']['commit']
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=False)


def git(repo, *values):
    return subprocess.check_output(['git', '-C', str(repo), *values], text=True).strip()


def clean():
    assert git(CONTROL, 'rev-parse', 'HEAD') == EXPECTED
    assert not git(CONTROL, 'status', '--porcelain', '--untracked-files=all')


clean()
env = {k: v for k, v in os.environ.items() if k not in
       ('RUN_ID', 'RUN_DIR', 'RUN_MANIFEST', 'CIRRODATA_WORKSPACE', 'PYTHONPATH', 'CIRRODATA_SKILLS_ROOT')}
env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(CONTROL), CIRRODATA_SKILLS_ROOT=str(CONTROL),
           PIP_NO_INDEX='1', PIP_NO_BUILD_ISOLATION='0', PIP_DISABLE_PIP_VERSION_CHECK='1')
commands = []
adaptations = []


def run(command, name, allowed=(0,)):
    started = time.monotonic()
    with (out / (name + '.log')).open('xb') as stream:
        result = subprocess.run(command, cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    row = {'command': command, 'cwd': str(CONTROL), 'returncode': result.returncode,
           'elapsed_seconds': time.monotonic() - started, 'log_sha256': sha(out / (name + '.log'))}
    commands.append(row)
    save(out / (name + '-execution.json'), row)
    assert result.returncode in allowed, name


def adapt(source, target, replacements):
    raw = source.read_text()
    rows = []
    for old, new in replacements:
        count = raw.count(old)
        assert count, old
        raw = raw.replace(old, new)
        rows.append({'old': old, 'new': new, 'count': count})
    with target.open('x') as stream:
        stream.write(raw)
    adaptations.append({'source': str(source), 'source_sha256': sha(source),
                        'target': target.name, 'target_sha256': sha(target), 'replacements': rows})


bindings = json.loads(Path('/private/tmp/cirrodata-bounded-20261115/indexes.json').read_text())
mapping = {row['baseline']: row for row in bindings}
repo31 = mapping['7f5ba43de6c7f148e1dacdb7cb838394d2ec1537']['repo']
repo41 = mapping['5dbec55b399c2c4323f565bb2c6745cacb574416']['repo']
repo40 = mapping['bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36']['repo']

try:
    if args.phase == 'recovery':
        for name in ('recover', 'drift'):
            source = REPO / 'evaluation/evidence/0.18.0/clean-e1687df-v1/recovery' / (name + '.py')
            replacements = [('/private/tmp/v018-clean-quality.SvHoIv/control', str(CONTROL)),
                            ('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31', repo31)]
            if name == 'recover':
                replacements.append(('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41', repo41))
            adapt(source, out / (name + '.py'), replacements)
            run([sys.executable, '-B', str(out / (name + '.py')), EXPECTED], name)
    elif args.phase == 'nonregression':
        source = REPO / 'evaluation/evidence/0.18.0/final-4b13e25-v1/non-regression/replay.py'
        old = next(line for line in source.read_text().splitlines() if line.startswith(' index=Path('))
        indexes = {'branch-3.1': mapping['7f5ba43de6c7f148e1dacdb7cb838394d2ec1537']['index'],
                   'branch-4.0': mapping['bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36']['index'],
                   'branch-4.1': mapping['5dbec55b399c2c4323f565bb2c6745cacb574416']['index']}
        adapt(source, out / 'replay.py', [('/private/tmp/v018-final-frozen.gPoEVE/control', str(CONTROL)),
              ('/private/tmp/v018-source-31-20261111', repo31), ('/private/tmp/v018-source-41-20261111', repo41),
              ('/private/tmp/v018-retrieval-clean.QQXOfu/doris40', repo40),
              (old, ' index=Path(' + repr(indexes) + '[branch])')])
        run([sys.executable, '-B', str(out / 'replay.py'), EXPECTED], 'nonregression')
    elif args.phase == 'package':
        run(['make', 'release-package', 'release-readiness', 'PYTHON=' + sys.executable,
             'RELEASE_BUILD_PYTHON=python3', 'RELEASE_DIST_DIR=' + str(out / 'dist'),
             'RELEASE_SMOKE_DIR=' + str(out / 'installed'), 'TEAM_TRIAL_REPORT=' + str(out / 'team-trial-report.json')],
            'release-package-readiness', allowed=(0, 2))
        # Readiness is expected to block reused 0.17 approval; package must have completed first.
        readiness = json.loads((out / 'dist/release-readiness.json').read_text())
        assert readiness['status'] == 'blocked' and readiness['automatic_release_authorized'] is False
        manifest = json.loads((out / 'dist/release-manifest.json').read_text())
        assert manifest['source_commit'] == EXPECTED and manifest['source_dirty'] is False
        assert manifest['product_version'] == '0.17.0'
        save(out / 'package-verdict.json', {'package_completed': True, 'readiness': readiness,
             'version_unchanged': True, 'internal_snapshot_only': True, 'publish_authorized': False,
             'build_config': 'offline pip wheel, installed setuptools/wheel, build isolation disabled'})
    elif args.phase == 'ci':
        parsed = 0
        for directory in ('cirrodata_skills', 'scripts', 'tests'):
            for path in (CONTROL / directory).glob('*.py'):
                ast.parse(path.read_bytes(), filename=str(path)); parsed += 1
        save(out / 'parse.json', {'parsed_files': parsed, 'python': sys.version, 'passed': True})
        run(['make', 'evaluate-localization-non-regression', 'evaluate-index-ranking', 'evaluate-clue-impact',
             'PYTHON=' + sys.executable, 'LOCALIZATION_CURRENT_PREDICTIONS=' + str(out / 'predictions'),
             'LOCALIZATION_CURRENT_REPORT=' + str(out / 'localization-current.json'),
             'LOCALIZATION_COMPARISON_REPORT=' + str(out / 'localization-comparison.json'),
             'INDEX_RANKING_REPORT=' + str(out / 'index-ranking.json'),
             'CLUE_IMPACT_REPORT=' + str(out / 'clue-impact.json')], 'local-ci-targets')
        save(out / 'remote-ci.json', {'executed': False, 'reason': 'no push or external CI authorized',
             'local_python': sys.version, 'matrix_3_10_through_3_14_not_claimed': True})
    elif args.phase == 'validation':
        previous = REPO / 'evaluation/validation-20261114-v1/execution-20261115'
        config = json.loads((previous / 'execution-config.json').read_text())
        config['controls'] = {'S4': EXPECTED}
        save(out / 'execution-config.json', config)
        source = previous / 'run.py'
        adapt(source, out / 'run.py', [
            ("BASE=Path('/private/tmp/cirrodata-validation-20261115'); control=BASE/('control-'+arm)",
             'BASE=HERE; control=Path(' + repr(str(CONTROL)) + ')'),
            ("if arm=='4b13e25':", "if arm=='S4':"),
            ("'index-62746-4b13e25'", "'index-62746-S4'"),
            ("if arm=='4b13e25' else", "if arm=='S4' else")])
        run([sys.executable, '-B', str(out / 'run.py'), 'S4'], 'final-prediction')
        result = json.loads((out / 'S4/result.json').read_text())
        assert result['outcome'] == 'report_produced' and result['labels_consumed'] is False
    clean()
    save(out / 'verification.json', {'candidate_commit': EXPECTED, 'phase': args.phase,
         'commands': commands, 'adaptations': adaptations, 'control_clean_after': True,
         'private_labels_read': False, 'runtime_Doris_executed': False})
except BaseException as exc:
    save(out / 'verification-failed.json', {'candidate_commit': EXPECTED, 'phase': args.phase,
         'commands': commands, 'adaptations': adaptations, 'error_type': type(exc).__name__, 'error': str(exc),
         'disposition': 'preserve_failure_no_behavior_retry'})
    raise
