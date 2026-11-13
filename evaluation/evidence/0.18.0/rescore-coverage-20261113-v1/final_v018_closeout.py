"""Fixed final verification only: no new inputs, labels, routing or authority."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args]).decode().strip()


def clean(repo, expected):
    if git(repo, 'rev-parse', 'HEAD') != expected or git(repo, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('exact clean committed checkout required: ' + str(repo))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def execute(output, expected, phase):
    clean(ROOT, expected)
    config = ROOT / 'evaluation/finalization/v0180-sources.json'
    sources = json.loads(config.read_bytes())['sources']
    if len(sources) != 6:
        raise ValueError('frozen six-source bindings required')
    from cirrodata_skills.index_binding import validate_index
    bindings = {}
    for row in sources:
        clean(Path(row['repo']), row['baseline'])
        bindings[row['baseline']] = validate_index(Path(row['repo']), Path(row['index']), row['baseline'])
    output.mkdir(parents=True, exist_ok=True)
    log = output / (phase + '.log')
    env = {k: v for k, v in os.environ.items() if k not in ('RUN_ID', 'RUN_MANIFEST', 'RUN_DIR', 'CIRRODATA_WORKSPACE')}
    env.update(PYTHONPATH=str(ROOT), CIRRODATA_SKILLS_ROOT=str(ROOT), PYTHONDONTWRITEBYTECODE='1')
    commands, adaptations = [], []
    def run(command, name=None):
        target = output / (name or phase + '.log')
        with target.open('xb') as stream:
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
        commands.append({'command': command, 'log': target.name, 'sha256': sha(target), 'returncode': result.returncode})
        if result.returncode:
            save(output / (phase + '-failed.json'), {'control_commit': expected, 'commands': commands,
                'disposition': 'preserved_failure_no_automatic_feature_expansion'})
            raise RuntimeError('fixed check failed: ' + str(target))
    def adapter(source, target, replacements):
        text = source.read_text()
        applied = []
        for old, new in replacements:
            count = text.count(old)
            if not count:
                raise ValueError('adapter anchor missing: ' + old)
            text = text.replace(old, new)
            applied.append({'old': old, 'new': new, 'count': count})
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream:
            stream.write(text)
        adaptations.append({'source': str(source.relative_to(ROOT)), 'source_sha256': sha(source),
                            'generated': str(target.relative_to(output)), 'generated_sha256': sha(target), 'replacements': applied})
    if phase == 'engineering':
        run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py', '-q'])
        run(['make', 'validate-skills', 'validate-script-versions', 'validate-localization-debt',
             'validate-release-state', 'evaluate-localization-baseline', 'validate-no-repo', 'PYTHON=' + sys.executable,
             'LOCALIZATION_EVAL_REPORT=' + str(output / 'localization-baseline.json'),
             'RUN_DIR=' + str(output / 'no-repo'), 'RUN_ID=v018-final-frozen',
             'VALIDATION_REPORT=' + str(output / 'no-repo/validation-report.md')], 'engineering-gates.log')
        for directory in ('cirrodata_skills', 'scripts', 'tests'):
            for path in (ROOT / directory).glob('*.py'):
                ast.parse(path.read_bytes(), filename=str(path))
    elif phase == 'investigation':
        command = [sys.executable, '-B', str(ROOT / 'evaluation/operators/replay_v018_retrieval.py'),
                   '--control', str(ROOT), '--commit', expected, '--output', str(output / 'investigation')]
        for row in sources:
            command += ['--repo', row['baseline'] + '=' + row['repo'], '--index', row['baseline'] + '=' + row['index']]
        save(output / 'investigation-arguments.json', command)
        run(command)
    elif phase == 'actions':
        source = ROOT / 'evaluation/operators/exercise_v018_written_reads.py'
        target = output / 'actions-adapter.py'
        adapter(source, target, [('dirty_control_development_reads', 'clean_commit_explicit_reads_not_quality_acceptance')])
        run([sys.executable, '-B', str(target), '--base', str(output / 'investigation'), '--output', str(output / 'actions')])
    elif phase == 'recovery':
        mapping = {r['baseline']: r['repo'] for r in sources}
        replacements = [('/private/tmp/v018-clean-quality.SvHoIv/control', str(ROOT)),
            ('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31', mapping['7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'])]
        for name in ('recover', 'drift'):
            extra = ([('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41', mapping['5dbec55b399c2c4323f565bb2c6745cacb574416'])]
                     if name == 'recover' else [])
            source = ROOT / 'evaluation/evidence/0.18.0/clean-e1687df-v1/recovery' / (name + '.py')
            target = output / 'recovery' / (name + '.py')
            adapter(source, target, replacements + extra)
            run([sys.executable, '-B', str(target), expected], 'recovery-' + name + '.log')
    elif phase == 'nonregression':
        source = ROOT / 'evaluation/evidence/0.18.0/clean-426eb36-type-helper-v1/non-regression/replay.py'
        text = source.read_text()
        # Exact path/configuration adaptation only; all selection/comparison
        # logic and the retained historical Cloud result stay unchanged.
        replacements = [('/Users/kingstar158/workspace/llm-agents/cirrodata-skills', str(ROOT)),
            ('/private/tmp/v018-protocol-build.Q96p9J/doris31', sources[0]['repo']),
            ('/private/tmp/v018-protocol-build.Q96p9J/doris41', sources[1]['repo'])]
        branch_indexes = {r['branch']: r['index'] for r in sources if r['branch'].startswith('branch-')}
        old = next(line for line in text.splitlines() if line.lstrip().startswith('index=') and 'index-' in line)
        replacements.append((old, ' index=' + 'Path(' + repr(branch_indexes) + '[branch])'))
        target = output / 'non-regression/replay.py'
        adapter(source, target, replacements)
        run([sys.executable, '-B', str(target), expected])
    elif phase == 'quality':
        from evaluation.investigation_quality import evaluate
        from evaluation.review_consumption import consume_reviews
        out = output / 'quality'; out.mkdir(exist_ok=False)
        def ref(path):
            return {'path': str(path.relative_to(output)), 'sha256': sha(path)}
        archive = ROOT / 'evaluation/evidence/0.18.0/clean-426eb36-type-helper-v1'
        def relocate(value):
            if isinstance(value, dict) and set(value) == {'path', 'sha256'}:
                source = archive / value['path']
                if not source.resolve().is_relative_to(archive) or sha(source) != value['sha256']:
                    raise ValueError('durable baseline reference drift')
                target = out / 'retained-baseline' / value['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists(): shutil.copyfile(source, target)
                if sha(target) != value['sha256']: raise ValueError('baseline copy drift')
                return ref(target)
            if isinstance(value, dict): return {k: relocate(v) for k, v in value.items()}
            if isinstance(value, list): return [relocate(v) for v in value]
            return value
        save(out / 'baseline.json', relocate(json.loads((archive / 'quality/baseline.json').read_bytes())))
        summary = json.loads((output / 'investigation/summary.json').read_bytes())
        if summary['control_commit'] != expected or len(summary['cases']) != 20:
            raise ValueError('fresh complete candidate predictions required')
        candidate = {'format': 'investigation-evaluation-arm/v2', 'arm': 'candidate', 'cases': {}}
        for row in summary['cases']:
            cid = row['case_id']; contract = output / 'investigation/workspace/runs' / cid / 'repair-cycle-input.json'
            raw = json.loads(contract.read_bytes()); evidence = Path(raw['evidence'][0]['path'])
            candidate['cases'][cid] = {'control_commit': expected, 'input': ref(evidence), 'contract': ref(contract),
                'report': ref(output / 'investigation/reports' / (cid + '.report.json')), 'result': None,
                'outcome': 'report_produced', 'provenance': {'summary': ref(output / 'investigation/summary.json'),
                'inventory': ref(output / 'investigation/inventory.json')}}
        save(out / 'candidate.json', candidate)
        packet = ROOT / 'evaluation/global-investigation-labels-v4'
        human = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
        approved = packet / 'review-submissions/2026-11-08-filled-delta-approved-v1'
        pref = lambda p: {'path': str(p.relative_to(packet)), 'sha256': sha(p)}
        kwargs = {'repositories': {r['baseline']: Path(r['repo']) for r in sources},
            'review_batch_ref': pref(approved / 'batch.json'), 'review_receipt_ref': pref(approved / 'receipt.json'),
            'extension_inventory_ref': pref(packet / 'extension-inventory-v1.json')}
        save(out / 'consumption.json', consume_reviews(packet, human, sha(human), **kwargs))
        for name in ('thresholds-v1.json', 'input-lock.json', 'scoring-protocol-v2.json'):
            shutil.copyfile(ROOT / 'evaluation/global-investigation-v1' / name, out / name)
        quality = evaluate(output, packet, human, sha(human), ref(out / 'baseline.json'), ref(out / 'candidate.json'),
            ref(out / 'thresholds-v1.json'), ref(out / 'input-lock.json'),
            scoring_protocol_ref=ref(out / 'scoring-protocol-v2.json'), **kwargs)
        save(out / 'quality.json', quality)
    else:
        raise ValueError('unknown fixed phase')
    clean(ROOT, expected)
    for row in sources:
        clean(Path(row['repo']), row['baseline'])
        if validate_index(Path(row['repo']), Path(row['index']), row['baseline']) != bindings[row['baseline']]:
            raise ValueError('source index changed during final verification')
    save(output / (phase + '-binding.json'), {'control_commit': expected, 'control_clean_before_and_after': True,
        'phase': phase, 'operator_sha256': sha(Path(__file__)), 'source_configuration_sha256': sha(config),
        'index_bindings': bindings, 'commands': commands, 'adaptations': adaptations,
        'runtime_executed': False, 'new_human_approvals': 0, 'new_permissions': [],
        'result': 'completed_not_release_authorization'})
    print(phase, 'FINAL_FROZEN_CHECK_COMPLETED', expected, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected', required=True)
    parser.add_argument('--phase', choices=('engineering', 'investigation', 'actions', 'recovery', 'nonregression', 'quality'), required=True)
    args = parser.parse_args()
    execute(args.output.resolve(), args.expected, args.phase)
