import unittest

from cirrodata_skills.helper_declarations import declarations
from scripts import build_repo_index


class HelperDeclarationTest(unittest.TestCase):
    def test_multiline_native_definition_not_template_call_or_prototype(self):
        text = '''template <typename T, bool nullable = false>
Status evaluate_values(const std::string& function_name,
                       const DataSet& values) {
 return Status::OK();
}
Status prototype(const DataSet& values);
void test_case() {
 static_cast<void>(evaluate_values<Type, true>(name, values));
}
'''
        rows = declarations(text, '.h')
        self.assertEqual(['evaluate_values'], [row['name'] for row in rows])
        self.assertEqual(2, rows[0]['line'])
        self.assertEqual(3, rows[0]['line_end'])
        self.assertTrue(rows[0]['signature'].endswith('{'))

    def test_cpp_comments_raw_strings_and_preprocessor_continuations_are_not_declarations(self):
        text = '''/* Status fake_one(int a,
 int b) {} */
const char* text = R"tag(
Status fake_two(int a,
 int b) {}
)tag";
#define DECLARE_HELPER(x) \\
Status fake_three(int a, \\
 int b) {}
const char* broken = R"tag(
Status fake_four(int a,
 int b) {}
'''
        self.assertEqual([], declarations(text, '.cpp'))

    def test_groovy_method_closure_and_multiline_parameters_have_exact_lines(self):
        text = '''class Harness {
 void compareRows(String query,
                  Object expected) { assert true }
 def checkPair = { String query -> assert true }
}'''
        rows = declarations(text, '.groovy')
        self.assertEqual(['compareRows', 'checkPair'], [row['name'] for row in rows])
        self.assertEqual([2, 4], [row['line'] for row in rows])
        self.assertEqual(3, rows[0]['line_end'])

    def test_groovy_triple_quoted_slashy_comments_and_plain_calls_are_not_definitions(self):
        text = '''def sql = """
void fake_one(String s) { }
"""
def regex = /void fake_two(String s) { }/
// void fake_three(String s) { }
compareRows("select f(1)")
return fake_four(value) { }
'''
        self.assertEqual([], declarations(text, '.groovy'))

    def test_bound_record_cap_and_non_supported_languages(self):
        text = ''.join(f'void helper{i}(String s) {{ }}\n' for i in range(220))
        self.assertEqual(200, len(declarations(text, '.groovy')))
        self.assertEqual(2, len(declarations(text, '.groovy', limit=2)))
        self.assertEqual([], declarations(text, '.java'))
        with self.assertRaises(ValueError):
            declarations(text, '.groovy', limit=201)

    def test_index_record_contract_and_legacy_single_line_native_record_are_preserved(self):
        cpp = 'Status already_known(int v) { return v; }\nStatus added(int a,\n int b) { return a; }\n'
        rows = build_repo_index.extract_symbols_regex('generic/test.h', 'Generic', 'cpp-header', cpp)
        self.assertEqual(['already_known', 'added'], [row.name for row in rows])
        self.assertEqual(1, rows[0].line_end)
        self.assertEqual(3, rows[1].line_end)
        groovy = build_repo_index.extract_symbols_regex('generic/Harness.groovy', 'Generic', 'groovy',
            'void compareRows(String q) { }\n')
        self.assertEqual('compareRows', groovy[0].name)
        self.assertEqual('regex', groovy[0].extraction_method)
