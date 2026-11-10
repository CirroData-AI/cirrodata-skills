import tempfile
import unittest

from cirrodata_skills.test_helper_clues import literal_helper_queries
from cirrodata_skills.sql_assertion_evidence import bind_golden
from tests import test_business_navigation as fixtures


class HelperAssertionNavigationTest(unittest.TestCase):
    def test_single_local_method_forwarder_binds_literal_to_exact_qt_sink(self):
        source = '''void compareQuery(String query) {
 order_qt_value(query)
}
 compareQuery("select special_value(1)")
'''
        value = literal_helper_queries(source, lambda q: 'special_value' in q)
        row = value['candidates'][0]['local_qt_forwarding']
        self.assertEqual('single_local_qt_parameter_forwarder', row['status'])
        self.assertFalse(row['required_test_authority'])
        query = value['static_qt_queries'][0]
        self.assertEqual('bound_static', bind_golden(query, '-- !value --\n1\n')['status'])
        self.assertEqual('tag_missing', bind_golden(query, '-- !other --\n1\n')['status'])

    def test_single_local_closure_and_comment_braces_preserve_body_binding(self):
        source = '''def compareQuery = { String query ->
 // a } brace is not the closure end
 qt_value query
}
 compareQuery("select special_value(1)")
'''
        value = literal_helper_queries(source, lambda q: True)
        row = value['candidates'][0]['local_qt_forwarding']
        self.assertEqual('single_local_qt_parameter_forwarder', row['status'])
        self.assertEqual(64, len(row['body_sha256']))
        self.assertTrue(value['static_qt_queries'][0]['tag_unique_in_source'])

    def test_repeated_dynamic_or_qualified_calls_never_make_a_unique_golden(self):
        base = 'void compareQuery(String query) {\n qt_value(query)\n}\n compareQuery("select special_value(1)")\n'
        for extra in (' compareQuery("select 2")\n', ' compareQuery(variable)\n',
                      ' receiver.compareQuery(variable)\n', ' qt_value "select 3"\n'):
            value = literal_helper_queries(base + extra, lambda q: 'special_value' in q)
            query = value['static_qt_queries'][0]
            self.assertFalse(query['tag_unique_in_source'])
            self.assertEqual('ambiguous_tag', bind_golden(query, '-- !value --\n1\n')['status'])

    def test_conditionals_multiple_sinks_interpolation_shadowing_and_setup_stay_unresolved(self):
        for body in ('if (flag) { qt_value(query) }', 'qt_value(query); qt_other(query)',
                     'qt_value("select ${query}")', 'def query = "other"; qt_value(query)',
                     'sql(query)', 'new CreateAction(query).run()', 'assertEquals(1, query)'):
            source = 'void compareQuery(String query) {\n' + body + '\n}\n compareQuery("select special_value(1)")\n'
            value = literal_helper_queries(source, lambda q: True)
            self.assertEqual([], value['static_qt_queries'], body)
            self.assertFalse(value['candidates'][0]['golden_binding'])

    def test_overloaded_missing_and_non_simple_parameters_never_bind(self):
        for definitions in ('', 'void compareQuery(String a, String b) { qt_value(a) }',
                            'void compareQuery(String query = "default") { qt_value(query) }',
                            'return compareQuery(query) { qt_value(query) }',
                            'throw compareQuery(query) { qt_value(query) }',
                            'void compareQuery(String query) { qt_value(query) }\nvoid compareQuery(int query) { qt_other(query) }'):
            value = literal_helper_queries(definitions + '\n compareQuery("select special_value(1)")\n', lambda q: True)
            self.assertEqual([], value['static_qt_queries'])

    def test_body_change_and_bound_candidate_budget_are_visible(self):
        source = 'void compareQuery(String query) {\n qt_value(query)\n}\n compareQuery("select special_value(1)")\n'
        a = literal_helper_queries(source, lambda q: True)['candidates'][0]['local_qt_forwarding']
        b = literal_helper_queries(source.replace('qt_value', 'order_qt_value'), lambda q: True)['candidates'][0]['local_qt_forwarding']
        self.assertNotEqual(a['body_sha256'], b['body_sha256'])
        self.assertFalse(b['required_test_authority'])

    def test_unrelated_class_or_nested_closure_definition_does_not_bind_bare_call(self):
        for source in (
                'class Other {\n void compareQuery(String query) { qt_value(query) }\n}\n',
                'def other = { ->\n def compareQuery = { query -> qt_value(query) }\n}\n'):
            value = literal_helper_queries(source + ' compareQuery("select special_value(1)")\n', lambda q: True)
            self.assertEqual([], value['static_qt_queries'])
            self.assertEqual('helper_declaration_and_call_scope_mismatch',
                             value['candidates'][0]['local_qt_forwarding']['status'])

    def test_investigator_reads_matching_golden_but_never_grants_test_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'special_value result is wrong', 'select special_value(1);', {
                'be/special.cpp': 'int special_value(int value) { return value; }',
                'regression-test/suites/x/test_special.groovy': '''suite("special") {
 def compareQuery = { query ->
  qt_value(query)
 }
 compareQuery("select special_value(1)")
}''',
                'regression-test/data/x/test_special.out': '-- !value --\n1\n',
            })
            row = next(r for r in report['files'] if r['path'].endswith('test_special.groovy'))
            self.assertEqual('bound_static', row['sql_assertion_evidence'][0]['golden']['status'])
            self.assertEqual('unreviewed', row['sql_assertion_evidence'][0]['coverage'])
            self.assertFalse(row['test_clue_assessment']['required_test_authority'])
            self.assertEqual([], report['required_tests'])
            self.assertEqual([], report['allowed_files'])
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)
