"""Explicit development reads of generated questions, never truth or authority."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action, action_status
from cirrodata_skills.investigation_session import inspect_next, fragment_status
from cirrodata_skills.investigation_feedback import hypothesis_feedback


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def exercise(base, output):
    summary = json.loads((base / 'summary.json').read_bytes())
    cases = summary['cases']
    if len(cases) != 20 or len({r['case_id'] for r in cases}) != 20:
        raise ValueError('explicit development reads require the complete frozen twenty-case arm')
    for row in cases:
        path = base / 'reports' / (row['case_id'] + '.report.json')
        if sha(path) != row['report_sha256']:
            raise ValueError('frozen development prediction drift')
    output.mkdir(exist_ok=False)
    workspace = base / 'workspace'
    candidates = []
    for path in sorted((base / 'reports').glob('*.report.json')):
        report = json.loads(path.read_bytes())
        for question in report['budget']['hypothesis_schedule']['query_proposals']:
            candidates.append((path, report, question))
    summaries, jobs = [], []
    for mode, field in (('helper', 'helper_invocations'), ('inherited', 'inherited_call_candidates'),
                        ('state', 'state_relation_evidence'), ('type_user', 'type_reference_evidence')):
        choices = [c for c in candidates if c[2].get('written_dependency', {}).get(field)]
        if not choices:
            summaries.append({'kind': mode, 'status': 'no_generated_question', 'quality_pass': False})
            continue
        if mode == 'state':
            # One generated state question per run, not an evaluator-selected
            # lifecycle path. Existing per-run fragment/action budgets apply.
            first_by_run = {}
            for choice in choices:
                first_by_run.setdefault(choice[1]['run_id'], choice)
            jobs.extend((mode, mode + '-' + run_id, choice) for run_id, choice in first_by_run.items())
        else:
            jobs.append((mode, mode, choices[0]))
    for mode, name, choice in jobs:
        original, report, question = choice
        run_id = report['run_id']
        source = workspace / 'inputs' / run_id / (name + '-source-report.json')
        shutil.copyfile(original, source)
        digest = sha(source)
        selected = prepare_proposal(workspace, run_id, source, digest, question['id'])
        state = action_status(workspace, run_id)
        planned = append_action(workspace, run_id, Path(selected['action_request']),
                                parent_sha256=state['parent_sha256'])
        observed = inspect_next(workspace, run_id, Path(selected['fragment_request']),
                                parent_sha256=fragment_status(workspace, run_id)['parent_sha256'])
        assessment = source.parent / (name + '-assessment.json')
        save(assessment, {'outcome': 'inconclusive', 'fragment_report_sha256': observed['sha256'],
            'observation': 'Read written declaration evidence only; actual dispatch, responsibility, '
                           'assertion coverage and runtime semantics remain unreviewed.'})
        resolved = append_action(workspace, run_id, assessment, parent_sha256=planned['sha256'])
        feedback = hypothesis_feedback(workspace, run_id, source, digest)
        repeated = inspect_next(workspace, run_id, Path(selected['fragment_request']),
                                parent_sha256=observed['sha256'])
        assert repeated['report']['round_read_bytes'] == 0
        assert not feedback['allowed_files'] and not feedback['required_tests']
        assert sha(original) == digest
        for artifact_kind, value in (('selection', selected), ('read', observed), ('resolution', resolved),
                                    ('feedback', feedback), ('repeat', repeated)):
            save(output / (name + '-' + artifact_kind + '.json'), value)
        summaries.append({'kind': mode, 'run_id': run_id, 'path': question['path'],
            'question_id': question['id'], 'prediction_sha256': digest,
            'source_bytes': observed['report']['round_read_bytes'],
            'repeat_source_bytes': repeated['report']['round_read_bytes'],
            'repeat_cache_bytes': repeated['report']['cache_read_bytes'],
            'helper_body_statuses': [r['body_evidence']['status'] for r in feedback['written_helper_reviews']],
            'interpretation': 'inconclusive', 'status': 'explicit_read_completed_not_quality_pass'})
    save(output / 'summary.json', {'classification': 'clean_commit_explicit_reads_not_quality_acceptance',
        'selection': 'first_generated_question_by_kind_and_first_state_question_per_run_no_label_or_root_cause_path',
        'operator_sha256': sha(Path(__file__)), 'cases': summaries,
        'new_approvals': 0, 'new_permissions': [], 'quality_metrics_calculated': False, 'release_ready': False})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    arguments = parser.parse_args()
    exercise(arguments.base, arguments.output)
