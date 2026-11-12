"""Freeze development evidence separately from clean-commit acceptance."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
OUT = ROOT / 'evaluation/evidence/0.18.0/inherited-helper-development-20261111-v1'
ROUNDS = [Path('/private/tmp/v018-inherited-helper-development-20261111-v2'),
          Path('/private/tmp/v018-inherited-helper-development-20261111-v3'),
          Path('/private/tmp/v018-inherited-helper-development-20261111-v4')]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def copy(source, relative):
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


final_log = Path('/private/tmp/v018-inherited-helper-full-tests-v4-20261111.log')
assert 'Ran 1052 tests' in final_log.read_text() and '\nOK\n' in final_log.read_text()
assert not OUT.exists()
OUT.mkdir()
summaries = []
for number, source in enumerate(ROUNDS, 2):
    inventory = json.loads((source / 'inventory.json').read_bytes())
    for row in inventory['files']:
        path = source / row['path']
        assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
    summary = json.loads((source / 'summary.json').read_bytes())
    assert len(summary['cases']) == 20 and summary['labels_consumed'] is False
    shutil.copytree(source, OUT / ('round-v' + str(number)), ignore=shutil.ignore_patterns('__pycache__'))
    summaries.append({'round': number, 'inventory_sha256': sha(source / 'inventory.json'),
        'attempts': 20, 'same_initial_path_order': sum(r['path_order_same'] for r in summary['cases']),
        'same_source_bytes': sum(r['source_bytes'] == r['prior_source_bytes'] for r in summary['cases']),
        'inherited_question_count': sum(len(r['inherited_parent_questions']) for r in summary['cases'])})
for number in (1, 2, 3):
    source = Path('/private/tmp/v018-inherited-helper-development-20261111-actions-v' + str(number))
    summary = json.loads((source / 'summary.json').read_bytes())
    assert summary['quality_metrics_calculated'] is False
    shutil.copytree(source, OUT / ('actions-v' + str(number)))
for source, relative in [
    (Path('/private/tmp/v018-inherited-helper-probe-20261111.log'), 'failures/index-prerequisite-v1.log'),
    (Path('/private/tmp/v018-inherited-helper-full-tests-20261111.log'), 'logs/tests-intermediate-1050.log'),
    (Path('/private/tmp/v018-inherited-helper-full-tests-final-20261111.log'), 'logs/tests-v2-1051.log'),
    (Path('/private/tmp/v018-inherited-helper-full-tests-v3-20261111.log'), 'logs/tests-v3-intermediate.log'),
    (final_log, 'logs/tests-v4-1052.log'),
    (Path('/private/tmp/v018-inherited-helper-gates-20261111.log'), 'logs/gates.log'),
    (Path('/private/tmp/v018-inherited-helper-probe-20261111-v2.log'), 'logs/replay-v2.log'),
    (Path('/private/tmp/v018-inherited-helper-probe-20261111-v3.log'), 'logs/replay-v3.log'),
    (Path('/private/tmp/v018-inherited-helper-probe-20261111-v4.log'), 'logs/replay-v4.log'),
    (Path('/private/tmp/v018-inherited-helper-actions-20261111.log'), 'logs/actions-v1.log'),
    (Path('/private/tmp/v018-inherited-helper-actions-20261111-v2.log'), 'logs/actions-v2.log'),
    (Path('/private/tmp/v018-inherited-helper-actions-20261111-v3.log'), 'logs/actions-v3.log'),
    (Path('/private/tmp/v018-written-read-prerequisite-guard-20261111.log'), 'failures/read-prerequisite-guard.log'),
    (Path('/private/tmp/v018-index-31-20261111/summary.json'), 'indexes/rebuilt-31-summary.json'),
    (Path('/private/tmp/v018-index-41-20261111/summary.json'), 'indexes/rebuilt-41-summary.json')]:
    copy(source, relative)
for relative in ('tests/test_inherited_call_candidates.py', 'tests/test_helper_fragment_review.py',
                 'evaluation/operators/probe_v018_typed_helpers.py',
                 'evaluation/operators/exercise_v018_written_reads.py'):
    copy(ROOT / relative, 'implementation/' + relative)
latest = json.loads((ROUNDS[-1] / 'summary.json').read_bytes())
for relative, digest in latest['product_source_sha256'].items():
    assert sha(ROOT / relative) == digest
    copy(ROOT / relative, 'implementation/' + relative)
copy(Path(__file__), 'freeze.py')
save(OUT / 'binding.json', {'classification': 'uncommitted_development_not_formal_acceptance',
    'control_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
    'rounds': summaries, 'all_inputs_preserved': True, 'original_predictions_overwritten': False,
    'index_rebuilds': 2, 'other_indexes_revalidated_and_reused': 4,
    'new_human_approvals': 0, 'new_permissions': [], 'quality_metrics_calculated': False,
    'runtime_or_repair_executed': False, 'release_ready': False,
    'predecessor_formal_inventory_sha256': 'd4ddeb88d79bf9ac41941265743f2a40ff5ec55ca4184d33024537ec979c1f30'})
members = [{'path': str(p.relative_to(OUT)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(OUT.rglob('*')) if p.is_file()]
save(OUT / 'inventory.json', {'files': members})
for row in members:
    path = OUT / row['path']
    assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
print('DEVELOPMENT_ARCHIVED', len(members), sha(OUT / 'inventory.json'))
