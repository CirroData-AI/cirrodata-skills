import unittest

from cirrodata_skills.test_helper_clues import literal_helper_queries


class HelperQueryCluesTest(unittest.TestCase):
    def test_literal_query_is_bound_to_helper_not_assumed_assertion(self):
        source = ' compareResults("select mystery(1)")\n'
        row = literal_helper_queries(source, lambda q: 'mystery' in q)['candidates'][0]
        self.assertEqual('compareResults', row['helper'])
        self.assertEqual('not_bound', row['helper_definition'])
        self.assertFalse(row['golden_binding'])
        self.assertFalse(row['required_test_authority'])

    def test_relevance_precedes_limit_without_converting_setup_to_test(self):
        source = ''.join(f' compareResults("create table t{i}(a int)")\n' for i in range(15))
        source += ' compareResults("select mystery(1)")\n'
        result = literal_helper_queries(source, lambda q: 'mystery' in q)
        self.assertEqual(1, len(result['candidates']))
        self.assertFalse(result['truncated'])

    def test_comments_strings_dynamic_multiline_tail_and_escaped_values_rejected(self):
        source = '''// compareResults("select mystery(1)")
String x = 'compareResults("select mystery(1)")'
 compareResults(query)
 compareResults("select ${value}")
 compareResults("select mystery(1)" + suffix)
 compareResults("select mystery(1)\\n")
 qt_query("select mystery(1)")
 sql("select mystery(1)")
'''
        self.assertEqual([], literal_helper_queries(source, lambda q: True)['candidates'])

    def test_multi_argument_and_qualified_calls_are_clues_only_not_static_assertions(self):
        source = ' compareResults("select mystery(1)", expected)\n obj.compareResults("select mystery(1)")\n'
        result = literal_helper_queries(source, lambda q: True)
        self.assertEqual(2, len(result['candidates']))
        self.assertEqual([], result['static_qt_queries'])
        self.assertTrue(all(not row['golden_binding'] and not row['required_test_authority']
                            for row in result['candidates']))

    def test_multiple_relevant_calls_are_bounded_and_unknown(self):
        source = ''.join(' compareResults("select mystery(1)")\n' for _ in range(10))
        result = literal_helper_queries(source, lambda q: True)
        self.assertEqual(8, len(result['candidates']))
        self.assertTrue(result['truncated'])
        with self.assertRaises(ValueError):
            literal_helper_queries(source, lambda q: True, limit=9)
