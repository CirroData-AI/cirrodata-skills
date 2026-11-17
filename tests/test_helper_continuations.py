import json
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.helper_continuations import declaration_catalog, helper_candidates, helper_delegations
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from tests import test_test_fragment_navigation as fragment_fixtures
from tests import test_business_navigation as fixtures


class HelperContinuationsTest(unittest.TestCase):
    def test_overloads_remain_candidates_and_truncated_body_cannot_delegate(self):
        entries = [dict(path='framework/Checks.groovy', line=line, signature='void check(String q) {')
                   for line in (2, 8)]
        entries.append(dict(path='framework/Checks.groovy', line=12, signature='void check(String q, int n) {'))
        catalog = declaration_catalog({'check': entries}, [dict(path='framework/Checks.groovy', blob_id='a' * 40)])
        self.assertEqual([2, 8], [r['line'] for r in helper_candidates(catalog, 'check', 'x.groovy',
            [dict(written_argument_count=1)])])
        review = dict(review_question_id='q', invocation_mapping_candidates=[dict(candidate_parameter='q')],
            written_declaration_evidence=dict(status='declaration_body_truncated_or_over_budget'))
        self.assertEqual([], helper_delegations([dict(id='q')], [review], {}, catalog, {}))

    def test_catalog_uses_only_bound_metadata_and_caps_output(self):
        rows = {'check': [dict(path='framework/Checks.groovy', line=4, signature='void check(String sql) {'),
                          dict(path='unbound/Other.groovy', line=1, signature='void check() {')]}
        catalog = declaration_catalog(rows, [dict(path='framework/Checks.groovy', blob_id='a' * 40)])
        self.assertEqual(1, len(catalog['declarations']))
        self.assertEqual(0, catalog['source_bytes_read'] + catalog['metadata_tree_lookups'])
        self.assertFalse(catalog['required_test_authority'])
        self.assertEqual([], helper_candidates(catalog, 'check', 'x.groovy', [dict(written_argument_count=2)]))
        rows['check'] *= 600  # Duplicate metadata does not consume the cap.
        self.assertFalse(declaration_catalog(rows, [dict(path='framework/Checks.groovy', blob_id='a' * 40)])['truncated'])
        rows = {f'check{i}': [dict(path='framework/Checks.groovy', line=i + 1, signature='void x() {')]
                for i in range(600)}
        limited = declaration_catalog(rows, [dict(path='framework/Checks.groovy', blob_id='a' * 40)])
        self.assertTrue(limited['truncated'])
        self.assertEqual(512, len(limited['declarations']))
        self.assertLessEqual(limited['retained_bytes'], limited['max_bytes'])

    def test_deferred_sql_finds_exact_cross_file_declaration_and_observed_delegation(self):
        with tempfile.TemporaryDirectory() as directory:
            framework = 'framework/Checks.groovy'
            large = 'regression-test/suites/x/large_cases.groovy'
            framework_text = '''class Checks {
 void seedCheck(String statement) { sql(statement) }
 void compareQuery(String query) {
  def actual = executeQuery(query)
  if (flag) { assertEquals(expected, actual) }
 }
 Object executeQuery(String statement) { return sql(statement) }
}
''' + '// padding\n' * 7000
            report = fixtures.BusinessNavigationTest().report(directory, 'Wrong result', 'select mystery(1);', {
                'src/value.cpp': 'int mystery(int x) { return x; }',
                'regression-test/suites/x/seed.groovy': 'seedCheck("select mystery(0)")\n',
                large: '// padding\n' * 8500 + 'compareQuery("select mystery(1)")\n',
                framework: framework_text})
            workspace = Path(directory) / 'workspace'; source = workspace / 'inputs/business/source.json'
            source.write_text(json.dumps(report))
            self.assertNotIn(large, [r['path'] for r in report['files']])
            catalog = report['budget']['helper_declaration_catalog']
            self.assertTrue(any(r['symbol'] == 'compareQuery' and r['path'] == framework for r in catalog['declarations']))
            original = next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['path'] == large)
            runner = fragment_fixtures.TestFragmentNavigationTest()
            runner.resolve(workspace, source, original)
            feedback = hypothesis_feedback(workspace, 'business', source, sha256_file(source))
            helper = next(q for q in feedback['continuation_proposals'] if q['question_kind'] == 'inspect_fragment_test_helper')
            self.assertEqual(framework, helper['path'])
            self.assertEqual(3, helper['fragment_request']['fragments'][0]['line_start'])
            self.assertEqual(large, helper['continuation_anchor']['path'])
            first, assessed, _ = runner.resolve(workspace, source, helper, feedback['action_parent_sha256'])
            self.assertEqual(len(framework_text.encode()), first['report']['round_read_bytes'])
            feedback = hypothesis_feedback(workspace, 'business', source, sha256_file(source))
            review = feedback['written_helper_reviews'][0]
            self.assertEqual('exact_read_declaration_body', review['written_declaration_evidence']['status'])
            self.assertEqual(helper['id'], review['selected_proposal_id'])
            self.assertEqual('query', review['invocation_mapping_candidates'][0]['candidate_parameter'])
            self.assertIn('assertEquals', [c['symbol'] for c in review['written_declaration_evidence']['calls']])
            self.assertTrue(review['written_declaration_evidence']['written_branch_regions'])
            delegated = next(q for q in feedback['continuation_proposals'] if q['question_kind'] == 'inspect_fragment_helper_delegation')
            self.assertEqual('executeQuery', delegated['fragment_request']['fragments'][0]['anchor_symbol'])
            second, _, _ = runner.resolve(workspace, source, delegated, assessed['sha256'])
            self.assertEqual(0, second['report']['round_read_bytes'])
            self.assertEqual(len(framework_text.encode()), second['report']['cache_read_bytes'])
            before = {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
            feedback = hypothesis_feedback(workspace, 'business', source, sha256_file(source))
            self.assertEqual(2, len(feedback['written_helper_reviews']))
            self.assertEqual({helper['id'], delegated['id']}, {r['selected_proposal_id'] for r in feedback['written_helper_reviews']})
            self.assertFalse(feedback['continuation_proposals'])
            self.assertFalse(feedback['required_tests'] or feedback['allowed_files'] or feedback['automatic_mutation_authorized'])
            from cirrodata_skills.investigation_guidance import investigation_guidance
            summary = investigation_guidance(workspace, 'business', source_path=source,
                source_sha256=sha256_file(source))['investigation_summary']
            gaps = [g for g in summary['gaps'] if g['kind'] == 'helper_declaration_or_semantics_unresolved']
            self.assertEqual(2, len(gaps))
            self.assertTrue(all('No unique helper' not in g['stop_reason'] for g in gaps))
            self.assertTrue(any(c['symbol'] == 'assertEquals' for g in gaps for c in g['written_calls']))
            self.assertEqual(before, {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()})
