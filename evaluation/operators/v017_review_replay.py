"""Source-only development replay. Prepare real review tokens; never approve them."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def selection(number: int) -> dict:
    if number == 68716:
        source = 'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java'
        test = 'regression-test/suites/function_p0/test_substring_index_columns.groovy'
        assertions = [
            ('fold_rightmost', "select /*+ SET_VAR(debug_skip_fold_constant=false, enable_sql_cache=false) */ substring_index('aaa', 'aa', -1)", [['']]),
            ('execute_rightmost', "select /*+ SET_VAR(debug_skip_fold_constant=true, enable_sql_cache=false) */ substring_index('aaa', 'aa', -1)", [['']]),
            ('column_rightmost', 'select /*+ SET_VAR(enable_sql_cache=false) */ substring_index(source_str, delimiter, count_val) from test_dynamic_params where id = 11', [['']]),
            ('positive_overlap', "select substring_index('aaa', 'aa', 1)", [['']]),
            ('ordinary_reverse', "select substring_index('a,b,c', ',', -2)", [['b,c']]),
            ('beyond_occurrences', "select substring_index('aaa', 'aa', -5)", [['aaa']]),
            ('nullable_control', "select substring_index(cast(null as string), 'aa', -1)", [[None]]),
            ('overlap_suffix', "select substring_index('baaab', 'aa', -1)", [['b']]),
        ]
        source_lines, test_lines = (801, 827), (91, 109)
        responsibility = 'FE method splits from the left even for negative counts; change folding direction here. BE is a read-only semantic comparison, not a permitted companion edit.'
        behavior = 'Negative counts locate the rightmost non-overlapping delimiter. Add row (11, aaa, aa, -1) to test_dynamic_params before new assertions, restore session state and preserve suite cleanup. Literal folding, fold-disabled execution and the column result must be the empty string, not merely equal to each other.'
    else:
        source = 'fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java'
        test = 'regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy'
        prefix = 'select a.k from review_limit_a a where '
        assertions = [
            ('offset_exists', prefix + 'exists (select 1 from review_limit_b b where b.k = a.k limit 1 offset 1) order by a.k', [['1']]),
            ('zero_exists', prefix + 'exists (select 1 from review_limit_b b where b.k = a.k limit 0) order by a.k', []),
            ('top_one_in', prefix + 'a.x in (select b.v from review_limit_b b where b.k = a.k order by b.v desc limit 1) order by a.k', [['2']]),
            ('positive_exists', prefix + 'exists (select 1 from review_limit_b b where b.k = a.k limit 1) order by a.k', [['1'], ['2']]),
            ('uncorrelated_zero', prefix + 'exists (select 1 from review_limit_b b limit 0) order by a.k', []),
            ('uncorrelated_positive', prefix + 'exists (select 1 from review_limit_b b limit 1) order by a.k', [['1'], ['2']]),
            ('having_filter', prefix + 'exists (select count(*) from review_limit_b b where b.k = a.k having count(*) > 1 limit 1) order by a.k', [['1']]),
            ('in_without_limit', prefix + 'a.x in (select b.v from review_limit_b b where b.k = a.k order by b.v desc) order by a.k', [['1'], ['2']]),
        ]
        source_lines, test_lines = (31, 44), (89, 106)
        responsibility = 'The correlated Apply rule removes the Limit child without checking limit zero, offset or EXISTS versus IN. Keep Sort elimination and its batch registration as read-only dependency review, not automatic companion edits.'
        behavior = 'Create isolated review_limit_a(k,x) rows (1,100),(2,300) and review_limit_b(k,v) rows (1,100),(1,200),(2,300); preserve old tests and clean up both tables. OFFSET requires two matches, LIMIT 0 is false, IN top-1 compares only the highest value. 4.1 runtime support remains unverified: unsupported syntax is a blocker, not permission to alter expectations.'
    return {'source_reviews': [{'path': source, 'line_start': source_lines[0], 'line_end': source_lines[1], 'rationale': responsibility}],
            'test_reviews': [{'path': test, 'line_start': test_lines[0], 'line_end': test_lines[1],
                'rationale': 'Existing suite is an authoring container, not proof of these missing boundary assertions; use unique new tags and exact golden rows.',
                'expected_behavior': behavior, 'coverage_decision': 'authoring_required',
                'planned_assertions': [{'tag': 'review_' + tag, 'sql': sql, 'expected_rows': rows}
                                       for tag, sql, rows in assertions]}]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--clean', action='store_true')
    parser.add_argument('--parallel', action='store_true', help='Run two independent read-only case workspaces concurrently')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from cirrodata_skills.index_binding import validate_index
    from scripts.replay_localization_cohort import control_plane_state, repository_state
    base, repo = args.output.resolve(), args.repo.resolve()
    base.mkdir(exist_ok=False)
    workspace = base / 'replay'
    workspace.mkdir()
    frozen = root / 'evaluation/evidence/development-2026-10-24-two-families-v1'
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    old = {str(p.relative_to(root)): sha(p) for p in (root / 'evaluation/evidence').glob('development-2026-10-24-*/**/*') if p.is_file()}
    control, target = control_plane_state(root), repository_state(repo)
    if args.clean:
        assert control['worktree_clean'], 'formal replay requires a clean committed control plane'
    assert target == {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
    shutil.copytree(args.index, workspace / 'repo-index')
    index = validate_index(repo, workspace / 'repo-index', target['head'])
    env = dict(os.environ)
    if sys.platform == 'darwin':
        env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
        env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
    commands = []
    def execute(arguments, output):
        commands.append(arguments)
        with output.open('x') as stream:
            result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *arguments], cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f'{output}: exit {result.returncode}')
    def replay_case(number):
        original, run_id = f'development-{number}-41-v1', f'development-{number}-41-v4'
        path = workspace / 'inputs' / run_id / 'input.yaml'
        path.parent.mkdir(parents=True)
        path.write_bytes((frozen / 'frozen-inputs-v2' / original / 'input.yaml').read_bytes())
        query = json.loads((frozen / 'replay/runs' / original / 'repair-cycle-input.json').read_text())['query']
        execute(['bootstrap', '--workspace', str(workspace), '--run-id', run_id, '--repo', str(repo), '--base-ref', target['head'],
                 '--query', query, '--evidence', str(path)], base / f'{number}-bootstrap.log')
        options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={target["head"]}', f'QUERY={query}',
            'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
            'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144']
        for command, extra in [('init-run', []), ('import-issue-evidence', [f'ISSUE_EVIDENCE={path}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium']),
                               ('cirrodata-patch-plan', []), ('cirrodata-context-pack', []), ('spec-change', []), ('apply-patch-plan', [])]:
            execute(['make', '--workspace', str(workspace), command, *options, *extra], base / f'{number}-{command}.log')
        run = workspace / 'runs' / run_id
        execute(['replay', 'investigate', '--workspace', str(workspace), '--run-id', run_id], run / 'investigation.json')
        manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
        assert manifest['mode'] == 'semantic_review_required' and manifest['allowed_files'] == []
        assert len(manifest['semantic_review']['candidate_files']) == len(manifest['required_tests']) == 1
        review = run / 'review-selection.json'
        review.write_text(json.dumps(selection(number), ensure_ascii=False, indent=2) + '\n')
        execute(['replay', 'review-prepare', '--workspace', str(workspace), '--run-id', run_id,
                 '--investigation', str(run / 'investigation.json'), '--selection', str(review)], base / f'{number}-review-prepare.log')
        proposal = json.loads((run / 'localization-review/review-proposal.json').read_text())
        assert proposal['payload']['authority'] == 'approve_declared_candidates_only'
        assert proposal['payload']['execution_authorized'] is False
        assert not (run / 'localization-review/approved-review.json').exists()
        assert not (run / 'candidate').exists()
        return {'issue': number, 'run_id': run_id, 'input_sha256': sha(path),
            'same_input': sha(path) == sha(frozen / 'frozen-inputs-v2' / original / 'input.yaml'),
            'same_query': json.loads((run / 'repair-cycle-input.json').read_text())['query'] == query,
            'mode': manifest['mode'], 'allowed_files': [], 'pending': manifest['semantic_review'],
            'required_tests': manifest['required_tests'], 'manifest_sha256': sha(run / 'patch-apply/patch-edit-manifest.json'),
            'review_token': proposal['approval_token'], 'review_approved': False}
    if args.parallel:
        with ThreadPoolExecutor(max_workers=2) as pool:
            cases = list(pool.map(replay_case, (68716, 69490)))
    else:
        cases = [replay_case(number) for number in (68716, 69490)]
    assert old == {str(p.relative_to(root)): sha(p) for p in (root / 'evaluation/evidence').glob('development-2026-10-24-*/**/*') if p.is_file()}
    assert control_plane_state(root) == control and repository_state(repo) == target
    assert validate_index(repo, workspace / 'repo-index', target['head']) == index
    report = {'status': 'clean_commit_review_pending' if args.clean else 'development_review_pending',
        'control': control, 'repository': target, 'index': index, 'index_reused_after_full_binding_validation': True,
        'cases': cases, 'budget': {'max_files': 11, 'max_bytes': 262144}, 'prior_evidence_unchanged': True,
        'prior_evidence_sha256': old, 'candidate_generated': False, 'runtime_executed': False,
        'held_out_claim': False, 'human_approvals_required': True, 'commands': commands}
    (base / 'formal-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
