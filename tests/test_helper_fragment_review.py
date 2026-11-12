import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from cirrodata_skills.helper_fragment_review import reviewed_helper_fragments
from cirrodata_skills.helper_call_evidence import inspected_helper_body
from cirrodata_skills.fragment_requests import LINE_VERSION


class HelperFragmentReviewTest(unittest.TestCase):
    def fixture(self):
        text = '''void compareQuery(Object expected, String query) {
 if (flag) { assertEquals(expected, sql(query)) }
 def actual = sql(query)
 assertEquals(expected, actual)
}
'''
        request = {'schema_version': LINE_VERSION, 'fragments': [{'path': 'framework/Checks.groovy',
            'line_start': 80, 'blob_id': 'a' * 40, 'anchor_symbol': 'compareQuery',
            'length': 8192, 'terms': ['compareQuery']}]}
        question = {'id': 'q', 'hypothesis_id': 'h', 'path': 'framework/Checks.groovy',
            'blob_id': 'a' * 40, 'fragment_request': request,
            'written_dependency': {'helper_invocations': [{'line': 12, 'query_sha256': 'b' * 64,
                'written_argument_count': 2, 'query_argument_index': 1, 'receiver': 'framework',
                'invocation_form': 'written_method'}]}}
        rows = [{'hypothesis_id': 'h', 'events': [{'sequence': 2, 'fragment_report_sha256': 'f' * 64}]}]
        fragment = {'path': question['path'], 'blob_id': question['blob_id'], 'line_start': 80,
                    'length': 8192, 'terms': ['compareQuery'], 'text': text,
                    'excerpt_sha256': hashlib.sha256(text.encode()).hexdigest()}
        return question, rows, {'f' * 64: {'fragments': [fragment]}}

    def test_read_cross_file_body_retains_conditional_parameter_and_comparator_facts(self):
        question, rows, reports = self.fixture()
        result = reviewed_helper_fragments([question], rows, reports)[0]
        self.assertEqual('query', result['invocation_mapping_candidates'][0]['candidate_parameter'])
        self.assertEqual('sql', result['invocation_mapping_candidates'][0]['written_parameter_sinks'][0]['symbol'])
        self.assertEqual('assertEquals', result['body_evidence']['written_result_uses'][0]['consumer_symbol'])
        self.assertIn('determine_which_written_branch_executes_for_the_frozen_input', result['discriminating_checks'])
        self.assertIn('check_assignment_scope_reassignment_and_actual_comparator_implementation', result['discriminating_checks'])
        self.assertEqual('not_verified', result['receiver_binding'])
        self.assertFalse(result['required_test_authority'] or result['golden_binding'] or result['automatic_execution'])

    def test_unread_wrong_blob_line_range_or_terms_do_not_create_a_review(self):
        question, rows, reports = self.fixture()
        self.assertEqual([], reviewed_helper_fragments([question], rows, {}))
        for field, changed in [('blob_id', 'c' * 40), ('line_start', 81), ('length', 4096), ('terms', ['other'])]:
            variant = copy.deepcopy(reports)
            variant['f' * 64]['fragments'][0][field] = changed
            self.assertEqual([], reviewed_helper_fragments([question], rows, variant), field)

    def test_truncated_body_wrong_symbol_and_count_do_not_bind_a_parameter(self):
        question, rows, reports = self.fixture()
        fragment = reports['f' * 64]['fragments'][0]
        fragment['text'] = fragment['text'].split(' def actual')[0]
        fragment['excerpt_sha256'] = hashlib.sha256(fragment['text'].encode()).hexdigest()
        row = reviewed_helper_fragments([question], rows, reports)[0]
        self.assertEqual('local_body_missing_or_over_budget', row['body_evidence']['status'])
        self.assertIsNone(row['invocation_mapping_candidates'][0]['candidate_parameter'])
        self.assertNotIn('parameters', inspected_helper_body('void other() {}', 'compareQuery', 1))
        question, rows, reports = self.fixture()
        question['written_dependency']['helper_invocations'][0]['written_argument_count'] = 3
        row = reviewed_helper_fragments([question], rows, reports)[0]
        self.assertEqual('unresolved', row['invocation_mapping_candidates'][0]['status'])

    def test_exact_declaration_line_selects_no_other_overload_and_comments_are_not_calls(self):
        text = '''void compareQuery(String query) { sql(query) }
void compareQuery(Object expected, String query) {
 // assertEquals(expected, sql(query))
 String note = "assertEquals(expected, sql(query))"
 qt_value(query)
}
'''
        body = inspected_helper_body(text, 'compareQuery', 2)
        self.assertEqual(['expected', 'query'], body['parameters'])
        self.assertEqual(['qt_value'], [r['symbol'] for r in body['calls']])
        self.assertFalse(body['golden_binding'])

    def test_hash_drift_is_rejected_and_duplicate_history_does_not_double_count(self):
        question, rows, reports = self.fixture()
        rows[0]['events'].append(rows[0]['events'][0])
        self.assertEqual(1, len(reviewed_helper_fragments([question], rows, reports)))
        reports['f' * 64]['fragments'][0]['text'] += '// drift'
        with self.assertRaises(ValueError):
            reviewed_helper_fragments([question], rows, reports)

    def test_status_consumes_actual_read_cross_file_helper_without_source_writes(self):
        from tests import test_business_navigation as fixtures
        from cirrodata_skills.investigation_proposals import prepare_proposal
        from cirrodata_skills.investigation_cycle import append_action
        from cirrodata_skills.investigation_session import inspect_next
        from cirrodata_skills.investigation_feedback import hypothesis_feedback
        from cirrodata_skills.repair_cycle_bootstrap import sha256_file
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'mystery result wrong', 'select mystery(1);', {
                'be/mystery.cpp': 'int mystery(int x) { return x; }',
                'regression-test/suites/x/test_mystery.groovy': ' framework.compareQuery(1, "select mystery(1)")\n',
                'framework/Checks.groovy': '''class Checks {
 void compareQuery(Object expected, String query) {
  def actual = sql(query)
  assertEquals(expected, actual)
 }
}''',
            })
            workspace = Path(directory) / 'workspace'
            source = workspace / 'inputs/business/source.json'
            source.write_text(json.dumps(report))
            question = next(q for q in report['budget']['hypothesis_schedule']['query_proposals']
                            if q['path'] == 'framework/Checks.groovy')
            selected = prepare_proposal(workspace, 'business', source, sha256_file(source), question['id'])
            awaiting = append_action(workspace, 'business', Path(selected['action_request']))
            read = inspect_next(workspace, 'business', Path(selected['fragment_request']))
            response = source.parent / 'assessment.json'
            response.write_text(json.dumps({'outcome': 'inconclusive',
                'observation': 'Written comparator found; runtime receiver remains unknown.',
                'fragment_report_sha256': read['sha256']}))
            append_action(workspace, 'business', response, parent_sha256=awaiting['sha256'])
            before = {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
            feedback = hypothesis_feedback(workspace, 'business', source, sha256_file(source))
            row = feedback['written_helper_reviews'][0]
            self.assertEqual(read['sha256'], row['fragment_report_sha256'])
            self.assertEqual('query', row['invocation_mapping_candidates'][0]['candidate_parameter'])
            self.assertEqual('assertEquals', row['body_evidence']['written_result_uses'][0]['consumer_symbol'])
            self.assertFalse(row['required_test_authority'])
            self.assertEqual([], feedback['allowed_files'])
            self.assertEqual([], feedback['required_tests'])
            self.assertEqual(before, {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()})
