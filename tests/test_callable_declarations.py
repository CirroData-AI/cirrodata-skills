import unittest
import tempfile

from cirrodata_skills.callable_declarations import declaration_symbols


class CallableDeclarationTest(unittest.TestCase):
    def test_constant_and_return_names_supply_declared_symbols_not_dispatch_proof(self):
        text = '''struct OperationName { static constexpr auto spelling = "custom_value"; };
class Callable { public: String getLabel() const { return "custom_value"; } };
'''
        self.assertEqual(['Callable', 'OperationName', 'getLabel'], declaration_symbols(text, ['custom_value']))
        self.assertEqual([], declaration_symbols(text, ['different_value']))

    def test_comments_closed_scopes_and_embedded_strings_do_not_supply_symbols(self):
        text = '''class Finished {};
// const char* name = "custom_value";
String text = "return custom_value";
const char* standalone = "custom_value";
'''
        self.assertEqual([], declaration_symbols(text, ['custom_value']))

    def test_callable_declaration_is_read_before_argument_conversion_noise(self):
        from tests.test_business_navigation import BusinessNavigationTest
        with tempfile.TemporaryDirectory() as directory:
            report = BusinessNavigationTest().report(directory, 'Wrong boundary result',
                'SELECT custom_value(CAST(x AS INT));', {
                    'native/operation.cpp': 'struct OperationName { static constexpr auto spelling = "custom_value"; };\nint castToInt(int x) { return x; }',
                    'values/IntLiteral.java': 'class IntLiteral {\n public Object castToInt() { return null; }\n}',
                })
            self.assertEqual('native/operation.cpp', report['files'][0]['path'])
            self.assertIn('OperationName', report['files'][0]['native_symbol_candidates'])
            self.assertEqual(0, report['files'][0]['operation_evidence']['retrieval_priority'])
            self.assertLessEqual(report['budget']['total_search_probes'], report['budget']['max_terms'])
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])

    def test_primary_cast_does_not_gain_a_nested_callable_priority_override(self):
        from tests.test_business_navigation import BusinessNavigationTest
        with tempfile.TemporaryDirectory() as directory:
            report = BusinessNavigationTest().report(directory, 'CAST produces the wrong integer',
                'SELECT CAST(custom_value(x) AS INT);', {
                    'values/IntLiteral.java': 'class IntLiteral {\n public Object castToInt() { return null; }\n}',
                    'native/operation.cpp': 'struct OperationName { static constexpr auto spelling = "custom_value"; };',
                })
            self.assertEqual('values/IntLiteral.java', report['files'][0]['path'])
            self.assertEqual([], report['budget']['callable_declaration_probes'])
            self.assertEqual(0, report['problem_features']['operations'][0]['retrieval_priority'])
