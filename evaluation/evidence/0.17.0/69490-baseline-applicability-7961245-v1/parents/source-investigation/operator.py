from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OLD = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay/runs')
OUT = BASE / 'readonly-69490-v3'
assert not OUT.exists()
OUT.mkdir()
prefix = 'fe/fe-core/src/main/java/org/apache/doris/nereids/'
def sha(value):
    return hashlib.sha256(value).hexdigest()
def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO)
baseline = git('rev-parse', 'HEAD').decode().strip()
assert baseline == '5dbec55b399c2c4323f565bb2c6745cacb574416'
assert not git('status', '--porcelain').strip()
old_hashes = {str(path): sha(path.read_bytes()) for path in OLD.rglob('*') if path.is_file()}
citations = [
    (prefix + 'parser/LogicalPlanBuilder.java', 4487, 4502, 'parser_sort_then_limit'),
    (prefix + 'parser/LogicalPlanBuilder.java', 4534, 4549, 'parser_limit_offset_values'),
    (prefix + 'jobs/executor/Analyzer.java', 123, 138, 'analysis_bind_before_apply'),
    (prefix + 'jobs/executor/Analyzer.java', 208, 221, 'analysis_apply_later'),
    (prefix + 'rules/analysis/BindExpression.java', 1875, 1895, 'expression_analyzer_binding'),
    (prefix + 'rules/analysis/ExpressionAnalyzer.java', 125, 140, 'subexpression_analyzer_inheritance'),
    (prefix + 'rules/analysis/SubExprAnalyzer.java', 82, 119, 'exists_zero_offset_and_in_checks'),
    (prefix + 'rules/analysis/SubExprAnalyzer.java', 223, 246, 'in_root_limit_rejection_and_analysis'),
    (prefix + 'rules/analysis/SubExprAnalyzer.java', 300, 314, 'root_limit_predicates'),
    (prefix + 'jobs/executor/Rewriter.java', 227, 255, 'rewrite_order'),
    (prefix + 'rules/rewrite/EliminateLimitUnderApply.java', 31, 46, 'correlated_limit_deletion'),
    (prefix + 'rules/rewrite/EliminateSortUnderApply.java', 31, 55, 'unconditional_sort_deletion'),
    (prefix + 'rules/rewrite/batch/CorrelateApplyToUnCorrelateApply.java', 29, 52, 'registered_decorrelation_rules'),
    (prefix + 'rules/rewrite/UnCorrelatedApplyFilter.java', 52, 76, 'direct_filter_pattern'),
    (prefix + 'rules/rewrite/ExistsApplyToJoin.java', 80, 114, 'exists_semi_anti_join'),
    (prefix + 'rules/rewrite/InApplyToJoin.java', 120, 161, 'in_membership_join'),
    ('fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/AnalyzeSubQueryTest.java', 249, 269, 'adjacent_scalar_topn_rejection_tests'),
]
snapshots = []
for path, start, end, key in citations:
    blob = git('rev-parse', baseline + ':' + path).decode().strip()
    data = git('cat-file', 'blob', blob)
    assert data == (REPO / path).read_bytes()
    lines = data.decode('utf-8').splitlines(keepends=True)
    selected = ''.join(lines[start - 1:end])
    assert end <= len(lines)
    target = OUT / (key + '.txt')
    target.write_bytes(selected.encode('utf-8'))
    snapshots.append({'id': key, 'path': path, 'blob_id': blob, 'file_sha256': sha(data),
                      'line_start': start, 'line_end': end, 'lines_sha256': sha(selected.encode()),
                      'snapshot': target.name})

analyzer = (REPO / (prefix + 'rules/analysis/SubExprAnalyzer.java')).read_text()
assert analyzer.index('if (analyzedResult.rootIsLimitZero())') < analyzer.index('if (analyzedResult.isCorrelated() && analyzedResult.rootIsLimitWithOffset())')
assert 'return BooleanLiteral.of(exists.isNot());' in analyzer
assert 'Unsupported correlated subquery with a LIMIT clause with offset > 0 ' in analyzer
assert 'checkRootIsLimit(analyzedResult);' in analyzer
assert 'if (analyzedResult.rootIsLimit())' in analyzer
assert 'Unsupported correlated subquery with a LIMIT clause ' in analyzer
old_manifest = ROOT / 'evaluation/evidence/0.17.0/review-consumption-202bab2-v1/development-69490-41-v4/patch-apply/patch-edit-manifest.json'
manifest = json.loads(old_manifest.read_bytes())
assert len(manifest['allowed_files']) == 1 and manifest['allowed_files'][0].endswith('/EliminateLimitUnderApply.java')
assert prefix + 'rules/analysis/SubExprAnalyzer.java' not in manifest['allowed_files']
rows = [
    {'query_family': 'correlated EXISTS LIMIT 1 OFFSET 1', 'source_fact': 'When analyzed root is LogicalLimit, visitExistsSubquery rejects positive offset before returning the Exists expression.', 'runtime_observed': False, 'citations': ['exists_zero_offset_and_in_checks', 'root_limit_predicates']},
    {'query_family': 'EXISTS LIMIT 0', 'source_fact': 'When analyzed root is LogicalLimit with zero limit, visitExistsSubquery returns a BooleanLiteral before the offset guard; plain EXISTS becomes false.', 'runtime_observed': False, 'citations': ['exists_zero_offset_and_in_checks', 'root_limit_predicates']},
    {'query_family': 'correlated IN ORDER BY LIMIT 1', 'source_fact': 'visitInSubquery invokes checkRootIsLimit; a correlated root LogicalLimit is rejected. Parser constructs Limit outside Sort.', 'runtime_observed': False, 'citations': ['exists_zero_offset_and_in_checks', 'in_root_limit_rejection_and_analysis', 'parser_sort_then_limit']},
]
report = {'status': 'baseline_semantics_and_scope_re_review_required', 'read_only': True,
    'baseline': baseline, 'case_classification': 'development; not held-out',
    'observations': rows, 'snapshots': snapshots,
    'conclusion': 'The one-file late rewrite hypothesis is not sufficient to justify the original eight success-result assertions on this exact baseline. Earlier analysis guards must be considered. This static investigation does not execute those SQL queries or establish that the issue reproduces here.',
    'scope_re_review_required': True, 'automatic_scope_expansion': False,
    'review_order': ['Choose and confirm an exact failing baseline versus treating current-4.1 behavior as compatibility/unsupported-feature evidence.',
        'Review expected behavior and analysis/rewrite responsibilities against that choice; do not silently replace success rows with exception assertions.',
        'Only then propose minimal production/companion/test scope and request a new bound review token.'],
    'test_review_candidates_not_permissions': [
        {'path': 'fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/AnalyzeSubQueryTest.java', 'purpose': 'Adjacent scalar TopN rejection tests exist; they are not current coverage of these EXISTS/IN cases. Exact new tests need review.'},
        {'path': 'regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy', 'purpose': 'Original approved success-result authoring container; eight plans remain unchanged and unexecuted.'}],
    'candidate_generated': False, 'executor_approved': False, 'runtime_executed': False,
    'old_prediction_or_label_rewritten': False,
    'search_notes': ['CheckAfterRewrite resides under rules/analysis, not rules/rewrite.',
                     'No EliminateLimitUnderApplyTest.java found at the initially guessed test path; no such test was claimed.'],
    'old_run_files_verified': len(old_hashes)}
assert all(sha(Path(path).read_bytes()) == value for path, value in old_hashes.items())
assert not git('status', '--porcelain').strip()
(OUT / 'investigation-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
shutil.copy2(Path(__file__), OUT / 'operator.py')
print(json.dumps({'status': report['status'], 'snapshots': len(snapshots), 'report': str(OUT / 'investigation-report.json')}, indent=2))
