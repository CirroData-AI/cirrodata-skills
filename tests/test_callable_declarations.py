import unittest
import tempfile

from cirrodata_skills.callable_declarations import declaration_symbols, executable_method_declarations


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

    def test_exec_function_binds_only_the_method_after_the_exact_annotation(self):
        text = '''class Functions {
  /*
  @ExecFunction(name = "other_value")
  public static long commentHit(long x) { return x; }
  */
  @Column(name = "other_value")
  public static long metadataOnly(long x) { return x; }
  @ExecFunction(name = "other_value_suffix")
  public static long otherAlias(long x) { return x; }
  @ExecFunction(name = "other_value")
  public static long field = 0;
  public static long afterField(long x) { return x; }
  @org.example.ExecFunction(name = "OTHER_VALUE")
  public static long actualAlias(long x) { return x; }
}
'''
        self.assertEqual([{'name': 'other_value', 'symbol': 'actualAlias', 'line': 14}],
                         executable_method_declarations(text, ['other_value']))

    def test_annotation_and_method_signature_in_a_java_text_block_are_not_code(self):
        text = '''class Documentation {
  static String example = """
  "
  @ExecFunction(name = "other_value")
  public static long fakeMethod(long x) { return x; }
  """;
}'''
        self.assertEqual([], executable_method_declarations(text, ['other_value']))

    def test_annotated_fold_method_and_native_counterpart_survive_setup(self):
        from cirrodata_skills.investigation_summary import summarize
        from tests.test_business_navigation import BusinessNavigationTest
        with tempfile.TemporaryDirectory() as directory:
            fe = 'java/Folds.java'
            be = 'native/ColumnOperation.cpp'
            report = BusinessNavigationTest().report(directory,
                'FE constant folding and column execution of MEASURE_POINT give different values',
                'CREATE TABLE t (k INT) DISTRIBUTED BY HASH(k);'
                'SELECT MEASURE_POINT(1); SELECT measure_point(k) FROM t;', {
                    fe: '''class Folds {
  public static int otherAction(int x) { return x; }
  @ExecFunction(name = "measure_point")
  public static int evaluatePoint(int x) { return x + 1; }
}''',
                    be: '''struct OperationName { static constexpr auto name = "measure_point"; };
int measure_point(int x) { return x; }
''',
                    'java/ColumnBinding.java': '''class ColumnBinding {
  @Column(name = "measure_point")
  public static int metadataOnly(int x) { return x; }
}''',
                    'ddl/Distribution.java': 'class Distribution {\n public Object distributionColumn() { return null; }\n}',
                })
            rows = {row['path']: row for row in report['files']}
            self.assertIn(fe, rows)
            self.assertIn(be, rows)
            self.assertEqual([{'name': 'measure_point', 'symbol': 'evaluatePoint', 'line': 4}],
                rows[fe]['operation_evidence']['annotated_callable_declarations'])
            self.assertTrue(any(row['symbol'] == 'evaluatePoint' and row['status'] == 'body_inspected'
                                for row in rows[fe]['implementation_evidence']))
            self.assertFalse(rows.get('java/ColumnBinding.java', {}).get('operation_evidence', {})
                             .get('annotated_callable_declarations'))
            proposals = report['budget']['hypothesis_schedule']['query_proposals']
            self.assertEqual([fe, be], [row['path'] for row in proposals[:2]])
            request = proposals[0]['fragment_request']['fragments'][0]
            self.assertEqual(['evaluatePoint'], request['terms'])
            resume = dict.fromkeys(('completed_rounds', 'charged_read_bytes', 'charged_cache_read_bytes',
                                   'unreported_read_bytes', 'remaining_read_bytes'), 0)
            summary = summarize({'fragment_resume': resume | {'status': 'ready'}, 'pending': None},
                {'source_binding': {}, 'problem_features': report['problem_features'], 'next_requests': proposals},
                {}, workspace=directory, run_id='business', source_path='first-pass.json', source_sha256='a'*64)
            self.assertEqual([fe, be], [row['fragment_request']['fragments'][0]['path']
                                       for row in summary['next_requests'][:2]])
            self.assertEqual(1, next(op['retrieval_priority'] for op in report['problem_features']['operations']
                                     if op['id'] == 'distribution_definition'))
            self.assertLessEqual(report['budget']['total_search_probes'], 12)
            self.assertFalse(report['automatic_mutation_authorized'])
