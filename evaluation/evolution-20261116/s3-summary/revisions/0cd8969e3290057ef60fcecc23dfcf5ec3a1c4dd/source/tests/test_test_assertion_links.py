import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from cirrodata_skills.test_assertion_links import (
    named_test_candidates, native_calls, native_helper_body, native_links, expected_error_links)
from cirrodata_skills.exception_test_clues import exception_test_clues
from cirrodata_skills.localization_investigation import git_prefix, investigate_run
from tests import test_localization_investigation as fixtures
from tests import test_business_navigation as indexed_fixtures

HELPER = '''template <typename ReturnType, bool nullable = false>
Status exercise(const std::string& function_name, const InputTypeSet& inputs,
                const DataSet& data) {
 auto function = SimpleFunctionFactory::instance().get_function(function_name, inputs, type);
 auto result = function->execute(context, block, arguments, output, count);
 EXPECT_EQ(Status::OK(), result);
 return result;
}
'''
NATIVE = '''#include "assertions.h"
TEST(ScalarTest, special_value_test) {
 std::string name = "special_value";
 InputTypeSet inputs = {};
 DataSet expected = {{{1}, 1}};
 static_cast<void>(exercise<DataTypeInt32, true>(name, inputs, expected));
}
'''
SUITE = '''import org.apache.doris.regression.action.TestAction
class Suite implements GroovyInterceptable {
 void test(Closure actionSupplier) { runAction(new TestAction(context), actionSupplier) }
 void runAction(SuiteAction action, Closure actionSupplier) {
  actionSupplier.setDelegate(action)
  actionSupplier.setResolveStrategy(Closure.DELEGATE_FIRST)
  actionSupplier.call(action)
  action.run()
 }
}
'''
ACTION = '''class TestAction implements SuiteAction {
 void sql(String sql, boolean setRandomParallel = true) { this.sql = sql }
 void exception(String exceptionMsg) { this.exception = exceptionMsg }
 ActionResult doRun(Connection conn) {
  try { (result, meta) = JdbcUtils.executeToList(conn, sql) }
  catch (Throwable t) { ex = t }
  return new ActionResult(result, ex, startTime, endTime, meta)
 }
 void run() {
  def result = doRun(context.getConnection())
  if (exception != null || result.exception != null) {
   def msg = result.exception?.toString()
   Assert.assertTrue("expected", msg != null && exception != null && msg.contains(exception))
  }
 }
}
'''
ERROR = '''suite("test_special_value") {
 test {
  sql "select special_value(1)"
  exception "bad input"
 }
}
'''
BASE = 'regression-test/framework/src/main/groovy/org/apache/doris/regression/'


class TestAssertionLinksTest(unittest.TestCase):
    def support(self, sources):
        def read(path, *, prefix):
            value = sources.get(path)
            if value is None:
                return {'path': path, 'status': 'deferred_budget'}, None
            raw = value.encode()
            return {'path': path, 'blob_id': 'a' * 40, 'offset': 0, 'length': len(raw),
                    'sha256': hashlib.sha256(raw).hexdigest(), 'truncated': False,
                    'status': 'full_blob_read'}, value
        return read

    def test_factory_execute_status_link_is_review_only_and_same_scope(self):
        calls = native_calls(NATIVE, ['special_value'])
        self.assertEqual(['special_value'], [r['term'] for r in calls])
        rows = native_links(NATIVE, 'be/test/x/value_test.cpp', ['special_value'],
                            self.support({'be/test/x/assertions.h': HELPER}))
        self.assertEqual(1, len(rows))
        self.assertEqual('native_factory_status_assertion', rows[0]['kind'])
        self.assertFalse(rows[0]['required_test_authority'])
        self.assertEqual('unreviewed', rows[0]['defect_coverage'])
        for bad in (HELPER.replace('EXPECT_EQ(Status::OK(), result);', ''),
                    HELPER.replace('function->execute', 'other->execute'),
                    HELPER.replace('get_function(function_name', 'get_function(other_name'),
                    HELPER.replace('EXPECT_EQ(Status::OK(), result);', 'EXPECT_EQ(Status::OK(), other);'),
                    HELPER + HELPER,
                    HELPER.replace('return result;', 'function = other;\n return result;')):
            self.assertIsNone(native_helper_body(bad, 'exercise'))

    def test_native_comments_reassignment_receiver_and_fixture_are_not_bound(self):
        for bad in ('/*' + NATIVE + '*/', NATIVE.replace('std::string', '// std::string'),
                    NATIVE.replace(' InputTypeSet', ' name = other;\n InputTypeSet'),
                    NATIVE.replace('exercise<DataType', 'receiver.exercise<DataType'),
                    NATIVE.replace('TEST(', 'TEST_F(')):
            self.assertEqual([], native_calls(bad, ['special_value']))

    def test_error_dsl_requires_live_framework_route_setters_and_assertion(self):
        forms = exception_test_clues(ERROR, lambda q: 'special_value' in q)['candidates']
        sources = {BASE + 'suite/Suite.groovy': SUITE, BASE + 'action/TestAction.groovy': ACTION}
        def links(source=ERROR, values=sources):
            return expected_error_links(source, 'regression-test/suites/x/test_value.groovy', forms, self.support(values))
        self.assertEqual(1, len(links()))
        for value in (ACTION.replace('Assert.assertTrue', '// Assert.assertTrue'),
                      ACTION.replace('msg.contains(exception)', 'true'),
                      ACTION.replace('this.exception = exceptionMsg', 'this.exception = other'),
                      ACTION.replace('JdbcUtils.executeToList(conn, sql)', 'JdbcUtils.executeToList(conn, other)'),
                      ACTION.replace('void run()', 'void unrelated()')):
            self.assertEqual([], links(values={**sources, BASE + 'action/TestAction.groovy': value}))
        for value in (SUITE.replace('action.run()', ''), SUITE.replace('DELEGATE_FIRST', 'OWNER_FIRST')):
            self.assertEqual([], links(values={**sources, BASE + 'suite/Suite.groovy': value}))
        self.assertEqual([], links(source='def test = { -> }\n' + ERROR))
        self.assertEqual([], links(values={}))

    def test_metadata_has_shared_cap_and_does_not_use_a_case_file_map(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'tests.jsonl').write_text('\n'.join(json.dumps(x) for x in [
                {'path': 'regression-test/suites/x/test_special_value.groovy'},
                {'path': 'be/test/x/value_test.cpp', 'registration_anchors': [{'name': 'function_special_value_test'}]},
                {'path': 'regression-test/suites/x/noise.groovy'}]))
            paths, stats = named_test_candidates(p, ['special_value'], available_bytes=10000)
            # Compound callable names are matched at registration-name boundaries.
            self.assertIn('regression-test/suites/x/test_special_value.groovy', paths)
            self.assertIn('be/test/x/value_test.cpp', paths)
            self.assertNotIn('regression-test/suites/x/noise.groovy', paths)
            self.assertEqual([], named_test_candidates(p, ['special_value'], available_bytes=1)[0])
            self.assertGreater(stats['metadata_bytes'], 0)

    def test_budgeted_helper_read_admits_test_but_never_authorizes_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _ = fixtures.LocalizationInvestigationTest().fixture(Path(directory), 'select special_value(1)', {
                'src/value.cpp': 'int special_value(int x) { return x; }',
                'be/test/x/value_test.cpp': NATIVE,
                'be/test/x/assertions.h': HELPER,
                'regression-test/suites/x/test_value.groovy': ERROR,
                BASE + 'suite/Suite.groovy': SUITE,
                BASE + 'action/TestAction.groovy': ACTION})
            report = investigate_run(workspace, 'test-run')
            selected = {r['path']: r for r in report['files']}
            self.assertIn('be/test/x/value_test.cpp', selected)
            self.assertIn('regression-test/suites/x/test_value.groovy', selected)
            self.assertTrue(selected['be/test/x/value_test.cpp']['static_assertion_links'])
            reads = report['budget']['test_assertion_support_reads']
            self.assertEqual(3, len(reads))
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)
            self.assertFalse(report['allowed_test_files'])
            self.assertFalse(report['required_tests'])
            self.assertFalse(report['automatic_mutation_authorized'])

    def test_named_primary_test_keeps_priority_despite_secondary_conversion(self):
        with tempfile.TemporaryDirectory() as directory:
            report = indexed_fixtures.BusinessNavigationTest().report(directory,
                'Wrong function result', 'SELECT special_value(CAST(x AS INT));', {
                    'src/value.cpp': 'constexpr auto name = "special_value";\n'
                                     'int special_value(int x) { return x; }',
                    'be/test/x/value_test.cpp': NATIVE,
                    'be/test/x/assertions.h': HELPER,
                    # Matching metadata is inspection evidence, not an assertion.
                    'regression-test/suites/x/test_special_value.groovy':
                        'suite("test_special_value") { sql "select 1" }',
                    'regression-test/suites/x/test_unrelated.groovy':
                        'suite("test_unrelated") { sql "select 1" }',
                })
            path = 'be/test/x/value_test.cpp'
            row = next(r for r in report['files'] if r['path'] == path)
            evidence = row['operation_evidence']
            self.assertEqual(0, evidence['retrieval_priority'])
            self.assertEqual('type_conversion', evidence['auxiliary_operation_evidence']['operation_id'])
            self.assertEqual(1, evidence['auxiliary_operation_evidence']['retrieval_priority'])
            scheduled = report['budget']['candidate_sampling']['scheduled_paths']
            self.assertLess(scheduled.index('src/value.cpp'), scheduled.index(path))
            self.assertTrue(row['static_assertion_links'])
            self.assertNotIn('regression-test/suites/x/test_special_value.groovy',
                             [r['path'] for r in report['files']])
            self.assertNotIn('regression-test/suites/x/test_unrelated.groovy', scheduled)
            self.assertFalse(report['allowed_test_files'])
            self.assertFalse(report['required_tests'])

    def test_primary_conversion_does_not_promote_its_named_argument_test(self):
        with tempfile.TemporaryDirectory() as directory:
            report = indexed_fixtures.BusinessNavigationTest().report(directory,
                'Wrong conversion result', 'SELECT CAST(special_value(x) AS INT);', {
                    'src/value.cpp': 'int special_value(int x) { return x; }',
                    'be/test/x/value_test.cpp': NATIVE,
                    'be/test/x/assertions.h': HELPER,
                })
            rows = [r for r in report['files'] if r['path'] == 'be/test/x/value_test.cpp']
            conversion = next(op for op in report['problem_features']['operations']
                              if op['id'] == 'type_conversion')
            self.assertEqual(0, conversion['retrieval_priority'])
            self.assertTrue(all(r.get('operation_evidence', {}).get('operation_id') !=
                                'named_callable_test_candidate' for r in rows))
            self.assertFalse(report['required_tests'])

    def test_prefix_reader_never_returns_unbudgeted_tail(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo = fixtures.LocalizationInvestigationTest().fixture(Path(directory), 'value', {
                'test/large.txt': 'a' * 70000 + 'FORBIDDEN_TAIL'})
            blob = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD:test/large.txt'], text=True).strip()
            content = git_prefix(repo, blob, 65536)
            self.assertEqual(65536, len(content))
            self.assertNotIn(b'FORBIDDEN_TAIL', content)
