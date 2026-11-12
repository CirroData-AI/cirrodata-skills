"""Archive incremental feedback consumption, not a new initial/quality arm."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
TMP = Path('/private/tmp')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def verify(directory):
    rows = json.loads((directory / 'inventory.json').read_bytes())['files']
    for row in rows:
        path = directory / row['path']
        if path.stat().st_size != row['size_bytes'] or sha(path) != row['sha256']:
            raise ValueError('sealed evidence drift: ' + str(path))
    return len(rows)


def freeze(output):
    predecessor = ROOT / 'evaluation/evidence/0.18.0/duty-semantics-development-20261112-v1'
    verify(predecessor)
    current = TMP / 'v018-written-feedback-20261112-v3'
    verify(current)
    summary = json.loads((current / 'summary.json').read_bytes())
    if summary['new_fragment_rounds'] != 0 or not summary['feedback_workspace_unchanged']:
        raise ValueError('feedback-only proof changed read history or workspace')
    log = TMP / 'v018-written-feedback-full-tests-20261112-v2.log'
    if 'Ran 1078 tests' not in log.read_text() or '\nOK\n' not in log.read_text():
        raise ValueError('current full test run incomplete or failing')
    for name, digest in summary['product_sha256'].items():
        if sha(ROOT / 'cirrodata_skills' / (name + '.py')) != digest:
            raise ValueError('product changed after feedback proof')
    output.mkdir(parents=True, exist_ok=False)
    for number in (1, 2, 3):
        shutil.copytree(TMP / ('v018-written-feedback-20261112-v' + str(number)),
                        output / ('feedback-v' + str(number)))
    def copy(source, relative):
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for path in ('v018-written-feedback-full-tests-20261112-v1.log',
                 'v018-written-feedback-full-tests-20261112-v2.log',
                 'v018-written-feedback-gates-20261112.log',
                 'v018-written-feedback-targeted-final-20261112.log'):
        copy(TMP / path, 'logs/' + path)
    for path in ('tests/test_dependency_fragment_review.py',
                 'evaluation/operators/reconsume_v018_written_feedback.py'):
        copy(ROOT / path, 'implementation/' + path)
    copy(Path(__file__), 'freeze.py')
    old_arm = predecessor / 'round-v5/summary.json'
    arm = json.loads(old_arm.read_bytes())
    order_changed = [r['case_id'] for r in arm['cases'] if not r['path_order_same']]
    cost_changed = [{'case_id': r['case_id'], 'before': r['prior_source_bytes'], 'after': r['source_bytes']}
                    for r in arm['cases'] if r['prior_source_bytes'] != r['source_bytes']]
    save(output / 'audit-correction.json', {'frozen_v5_summary_sha256': sha(old_arm),
        'same_order': 20 - len(order_changed), 'same_cost': 20 - len(cost_changed),
        'same_both': sum(r['path_order_same'] and r['prior_source_bytes'] == r['source_bytes'] for r in arm['cases']),
        'changed_order': order_changed, 'changed_cost': cost_changed,
        'meaning': 'Earlier prose conflated two eighteen-case counts; frozen per-case records and binding were not changed.'})
    reviews = sum(r['dependency_reviews'] for r in summary['cases'])
    complete = sum(r['complete_method_bodies'] for r in summary['cases'])
    matched = sum(r['state_body_hash_matches'] for r in summary['cases'])
    save(output / 'binding.json', {'classification': 'uncommitted_feedback_only_development',
        'tests': 1078, 'frozen_initial_cases_reused_not_replayed': 20,
        'completed_read_dependency_reviews': reviews, 'complete_written_method_bodies': complete,
        'state_target_body_matches': matched, 'additional_fragment_rounds': 0,
        'old_prediction_bytes_unchanged': True,
        'predecessor_inventory_sha256': sha(predecessor / 'inventory.json'),
        'old_pending_handoff_sha256': sha(predecessor / 'review-handoff/pending.json'),
        'new_review_forms': 0, 'new_independent_approvals': 0, 'new_permissions': [],
        'quality_metrics_calculated': False, 'doris_modified_or_run': False, 'release_ready': False,
        'remaining': ['permission/lifecycle investigation effectiveness', 'complex helper runtime value flow',
                      'independent context/coverage and storage labels', 'clean committed formal verification']})
    save(output / 'preserved-failures.json', {'attempts': [
        {'path': 'feedback-v1', 'reason': 'concurrent product drift detected; partial results not promoted'},
        {'path': 'feedback-v2', 'reason': '4.1 comparator overloads contradicted the single-declaration evaluation assumption'},
        {'path': 'feedback-v3', 'resolution': 'stable product and each exact declaration line retained; no runtime overload selection claimed'}]})
    save(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    print('FEEDBACK_DEVELOPMENT_ARCHIVED', verify(output), sha(output / 'inventory.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    freeze(parser.parse_args().output)
