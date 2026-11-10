import unittest

from cirrodata_skills.test_helper_clues import literal_helper_queries
from cirrodata_skills.helper_call_evidence import arguments


class ComplexHelperEvidenceTest(unittest.TestCase):
    def test_multi_parameter_closure_call_retains_position_branch_and_comparator(self):
        text = '''def compareQuery = { expected, query ->
 if (flag) { assertEquals(expected, sql(query)) }
 else { qt_value(query) }
}
 compareQuery.call([1], "select mystery(1)")
'''
        result = literal_helper_queries(text, lambda q: 'mystery' in q)
        row = result['candidates'][0]
        self.assertEqual('explicit_call', row['invocation_form'])
        self.assertEqual(1, row['query_argument_index'])
        self.assertEqual(2, row['written_argument_count'])
        body = row['helper_body_evidence']
        self.assertEqual(['expected', 'query'], body['parameters'])
        self.assertEqual(['if', 'else'], [r['kind'] for r in body['branches']])
        self.assertEqual({'assertEquals', 'sql', 'qt_value'}, {r['symbol'] for r in body['calls']})
        self.assertEqual('written_position_only_not_flow_proof', row['parameter_mapping_status'])
        self.assertEqual([], result['static_qt_queries'])
        self.assertFalse(row['golden_binding'])

    def test_framework_receiver_is_retained_but_local_same_name_not_bound(self):
        text = '''void compareQuery(String query) { qt_value(query) }
 framework.compareQuery("select mystery(1)", expected)
'''
        result = literal_helper_queries(text, lambda q: True)
        row = result['candidates'][0]
        self.assertEqual('framework', row['receiver'])
        self.assertEqual('receiver_framework_not_bound', row['helper_body_evidence']['status'])
        self.assertEqual([], result['static_qt_queries'])

    def test_literal_inside_expression_is_not_treated_as_argument_value(self):
        for invocation in ('compareQuery("select mystery(1)" + suffix, expected)',
                           'compareQuery(prefix + "select mystery(1)", expected)',
                           'compareQuery("select ${value}", expected)',
                           'compareQuery("select mystery(1)\\n", expected)',
                           'compareQuery("select mystery(1)", expected).verify()'):
            self.assertEqual([], literal_helper_queries(' ' + invocation + '\n', lambda q: True)['candidates'])

    def test_multiple_relevant_arguments_and_candidate_limit_remain_unknown(self):
        text = ' compareQuery("select one(1)", "select two(2)")\n' * 6
        result = literal_helper_queries(text, lambda q: True)
        self.assertEqual(8, len(result['candidates']))
        self.assertTrue(result['truncated'])
        self.assertEqual({0, 1}, {r['query_argument_index'] for r in result['candidates']})
        self.assertTrue(all(not r['required_test_authority'] for r in result['candidates']))

    def test_comments_and_strings_do_not_create_calls_or_body_facts(self):
        text = '''// compareQuery.call("select mystery(1)", expected)
String example = 'compareQuery.call("select mystery(1)", expected)'
'''
        self.assertEqual([], literal_helper_queries(text, lambda q: True)['candidates'])
        self.assertIsNone(arguments('(a, ]', 0))
        self.assertIsNone(arguments('(a,)', 0))
        self.assertIsNone(arguments('(' + 'x' * 8193 + ')', 0))

    def test_unrelated_scope_or_overloads_do_not_supply_local_comparator(self):
        for definition in ('class Other {\n void compareQuery(Object expected, String query) { assertEquals(expected, sql(query)) }\n}',
                           'void compareQuery(Object expected, String query) {}\nvoid compareQuery(String expected, Object query) {}'):
            row = literal_helper_queries(definition + '\n compareQuery(1, "select mystery(1)")\n', lambda q: True)['candidates'][0]
            self.assertNotIn('calls', row['helper_body_evidence'])
            self.assertFalse(row['required_test_authority'])

    def test_displaced_simple_call_cannot_borrow_selected_complex_query_hash(self):
        text = '''void simpleQuery(String query) { qt_value(query) }
 compareQuery(1, "select mystery(1)")
 simpleQuery("select mystery(1)")
'''
        result = literal_helper_queries(text, lambda q: True, limit=1)
        self.assertEqual('compareQuery', result['candidates'][0]['helper'])
        self.assertTrue(result['truncated'])
        self.assertEqual([], result['static_qt_queries'])

    def test_comparator_nesting_and_written_result_assignment_are_not_value_flow_proof(self):
        text = '''def compareQuery = { expected, query ->
 if (flag) { assertEquals(expected, sql(query)) }
 def actual = sql(query)
 assertEquals(expected, actual)
}
 compareQuery(1, "select mystery(1)")
'''
        row = literal_helper_queries(text, lambda q: True)['candidates'][0]
        body = row['helper_body_evidence']
        comparator = next(call for call in body['calls'] if call['symbol'] == 'assertEquals')
        self.assertEqual('sql', comparator['nested_argument_calls'][0]['symbol'])
        self.assertEqual(1, comparator['nested_argument_calls'][0]['argument_index'])
        self.assertEqual('actual', body['written_result_assignments'][0]['variable'])
        self.assertIn('not_verified', body['written_result_assignments'][0]['value_flow'])
        self.assertEqual('not_evaluated', body['control_flow'])
        self.assertFalse(row['required_test_authority'])
        self.assertFalse(row['golden_binding'])
