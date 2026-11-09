from __future__ import annotations

import unittest

from cirrodata_skills.sql_assertion_evidence import literal_queries, bind_golden, golden_path, relevant_query
from cirrodata_skills.implementation_evidence import implementation_evidence
from cirrodata_skills.source_clues import source_clues


FEATURES = {'function_calls': [], 'operations': [{'id': 'conversion', 'symbol_tokens': ['cast']}],
            'conversion_target_types': ['largeint']}


class SqlAssertionEvidenceTest(unittest.TestCase):
    def test_relevance_and_uniqueness_selection_precede_limit_without_hiding_duplicates(self):
        text = ''.join(f'qt_setup{i} "select 1"\n' for i in range(9))
        text += ''.join('qt_repeated "select custom_value(1)"\n' for _ in range(9))
        text += 'qt_actual "select custom_value(2)"\n'
        result = literal_queries(text, predicate=lambda sql: 'custom_value' in sql, prefer_unique=True)
        self.assertEqual(8, len(result['queries']))
        self.assertEqual('actual', result['queries'][0]['tag'])
        self.assertTrue(result['queries_truncated'])
        self.assertEqual('bound_static', bind_golden(result['queries'][0], '-- !actual --\n2\n')['status'])
        self.assertFalse(result['queries'][1]['tag_unique_in_source'])
        self.assertEqual('ambiguous_tag', bind_golden(result['queries'][1], '-- !repeated --\n1\n')['status'])

    def test_argument_cast_types_do_not_reject_plain_outer_function_assertions(self):
        policy = {'non_function_calls': [], 'sql_types': ['int', 'tinyint'], 'operations': [
            {'id': 'type_conversion', 'sql_calls': ['cast'], 'symbol_tokens': ['cast'], 'context_tokens': []}]}
        from cirrodata_skills.sql_problem_features import project_problem
        features = project_problem('select custom_value(cast(x as int))', policy, [])
        self.assertTrue(relevant_query('select custom_value(1)', features, policy))
        self.assertFalse(relevant_query('select different_value(1)', features, policy))
        primary = project_problem('select cast(custom_value(x) as int)', policy, [])
        self.assertFalse(relevant_query('select custom_value(1)', primary, policy))

    def test_literal_and_parenthesized_multiline_bind_by_tag(self):
        for text in ('qt_value "select cast(1 as largeint)"\n',
                     'order_qt_value(\n"""select\ncast(1 as largeint)"""\n)\n'):
            with self.subTest(text=text):
                query = literal_queries(text)['queries'][0]
                bound = bind_golden(query, '-- !other --\nwrong\n\n-- !value --\n1\n')
                self.assertEqual('value', query['tag'])
                self.assertEqual('bound_static', bound['status'])
                self.assertEqual(4, bound['block_line'])
                self.assertEqual(64, len(bound['block_sha256']))

    def test_comments_strings_and_slashy_literals_do_not_create_calls(self):
        text = '''// qt_false "select 1"
/* qt_false "select 1" */
def a = """qt_false "select 1""""
def b = $/
qt_false "select 1"
/$
def c = /
qt_false "select 1"
/
'''
        self.assertEqual([], literal_queries(text)['queries'])

    def test_dynamic_interpolated_concatenated_and_escaped_queries_are_unresolved(self):
        for text in ('qt_x query\n', 'qt_x "select $value"\n', 'qt_x "select 1" + suffix\n',
                     'qt_x "select \\n1"\n', 'receiver.qt_x "select 1"\n'):
            with self.subTest(text=text):
                result = literal_queries(text)
                self.assertEqual([], result['queries'])
                self.assertEqual(1, result['unresolved_calls'])

    def test_duplicate_or_missing_tags_never_bind(self):
        query = literal_queries('qt_x "select 1"\n')['queries'][0]
        self.assertEqual('tag_missing', bind_golden(query, '-- !y --\n1\n')['status'])
        self.assertEqual('ambiguous_tag', bind_golden(query, '-- !x --\n1\n-- !x --\n2\n')['status'])
        duplicate = literal_queries('qt_x "select 1"\nqt_x "select 2"\n')['queries'][0]
        self.assertEqual('ambiguous_tag', bind_golden(duplicate, '-- !x --\n1\n')['status'])

    def test_query_and_golden_hashes_bind_changes_and_do_not_confuse_tags(self):
        a = literal_queries('qt_x "select 1"\n')['queries'][0]
        b = literal_queries('qt_x "select 2"\n')['queries'][0]
        self.assertNotEqual(a['query_sha256'], b['query_sha256'])
        self.assertNotEqual(bind_golden(a, '-- !x --\n1\n')['block_sha256'],
                            bind_golden(a, '-- !x --\n2\n')['block_sha256'])
        self.assertEqual('tag_missing', bind_golden(a, '-- !x_other --\n1\n')['status'])

    def test_query_limits_and_default_layout_are_explicit(self):
        result = literal_queries(''.join(f'qt_x{i} "select 1"\n' for i in range(10)))
        self.assertEqual(8, len(result['queries']))
        self.assertTrue(result['queries_truncated'])
        self.assertEqual([], literal_queries('qt_x "' + 'a' * 8193 + '"\n')['queries'])
        self.assertEqual('regression-test/data/a/b.out', golden_path('regression-test/suites/a/b.groovy'))
        self.assertIsNone(golden_path('other/test.groovy'))

    def test_feature_match_requires_query_operation_and_target_not_background(self):
        policy = {'non_function_calls': [], 'sql_types': ['largeint', 'double'],
                  'operations': [{'id': 'conversion', 'sql_calls': ['cast'], 'symbol_tokens': ['cast'], 'context_tokens': []}]}
        self.assertTrue(relevant_query('select cast(1 as largeint)', FEATURES, policy))
        self.assertFalse(relevant_query('select cast(1 as double)', FEATURES, policy))
        self.assertFalse(relevant_query("select 'cast(1 as largeint)'", FEATURES, policy))


class ImplementationEvidenceTest(unittest.TestCase):
    def evidence(self, text):
        return implementation_evidence(text, source_clues(text, ['uncheckedCastTo'], test=False), FEATURES)

    def test_method_local_types_and_call_references_have_hash_and_span(self):
        text = 'Expression uncheckedCastTo(Type t) {\n return new LargeIntLiteral(value.convert());\n}\n'
        result = self.evidence(text)[0]
        self.assertEqual('body_inspected', result['status'])
        self.assertEqual(['largeint'], result['conversion_target_types'])
        self.assertEqual(['conversion'], result['operation_ids'])
        self.assertIn('LargeIntLiteral', result['call_references'])
        self.assertEqual(64, len(result['body_sha256']))
        self.assertEqual(3, result['end_line'])

    def test_types_only_in_other_method_comments_or_strings_are_not_responsibility(self):
        text = '''Expression uncheckedCastTo(Type t) {
  // new LargeIntLiteral(value)
  log("LargeIntLiteral");
  return value;
}
Expression other(Type t) { return new LargeIntLiteral(value); }
'''
        result = self.evidence(text)[0]
        self.assertEqual([], result['conversion_target_types'])
        self.assertNotIn('LargeIntLiteral', result['call_references'])

    def test_large_method_does_not_claim_inspected_body(self):
        result = self.evidence('Expression uncheckedCastTo(Type t) {' + ' ' * 8192 + 'return value;}')[0]
        self.assertEqual('body_deferred_budget', result['status'])
        self.assertNotIn('body_sha256', result)


if __name__ == '__main__':
    unittest.main()
