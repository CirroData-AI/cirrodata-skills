import unittest
from cirrodata_skills.groovy_body_navigation import declaration_facts


class GroovyBodyNavigationTest(unittest.TestCase):
    def test_generic_comparator_retains_callback_and_metadata_branch_without_flow_claim(self):
        text = '''static <T1,T2> String compare(Iterator<T1> expected, Iterator<T2> actual, Object meta) {
 if (meta != null) { return checkCell(expected.next(), actual.next()) }
 return transform.apply(actual.next())
}'''
        value = declaration_facts(text, 'compare', 1)
        self.assertEqual('exact_read_declaration_body', value['status'])
        self.assertIn('checkCell', [r['symbol'] for r in value['calls']])
        self.assertIn('transform.apply', [r['written_name'] for r in value['calls']])
        self.assertFalse(value['required_test_authority'] or value['golden_binding'])

    def test_read_delegation_constructor_not_mistaken_for_assertion(self):
        value = declaration_facts('void create(String query) {\n (new Action(context, query)).run()\n}', 'create', 1)
        self.assertEqual('exact_read_declaration_body', value['status'])
        self.assertIn('Action', [r['symbol'] for r in value['calls']])
        self.assertFalse(value['required_test_authority'])

    def test_truncated_wrong_anchor_and_return_call_never_borrow_a_body(self):
        self.assertNotEqual('exact_read_declaration_body', declaration_facts('void compare() { if (flag) {}', 'compare', 1)['status'])
        self.assertNotEqual('exact_read_declaration_body', declaration_facts('void compare() {}', 'compare', 2)['status'])
        self.assertNotEqual('exact_read_declaration_body', declaration_facts('return compare(query) { fake() }', 'compare', 1)['status'])
