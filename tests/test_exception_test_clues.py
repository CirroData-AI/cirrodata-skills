import tempfile
import unittest

from cirrodata_skills.exception_test_clues import exception_test_clues


class ExceptionTestCluesTest(unittest.TestCase):
    def test_literal_error_pair_is_explicitly_not_golden_coverage_or_authority(self):
        text = '''test {
 sql "select custom_value(1)"
 exception "an expected error"
}
'''
        rows = exception_test_clues(text, lambda query: 'custom_value' in query)['candidates']
        self.assertEqual(1, len(rows))
        self.assertEqual(64, len(rows[0]['query_sha256']))
        self.assertEqual(64, len(rows[0]['block_sha256']))
        self.assertFalse(rows[0]['golden_binding'])
        self.assertFalse(rows[0]['required_test_authority'])
        self.assertEqual('not_verified', rows[0]['framework_semantics'])

    def test_dynamic_or_ambiguous_forms_and_comments_do_not_become_error_pairs(self):
        for text in ('// test { sql "select custom_value(1)"; exception "x" }',
                     'test {\n sql query\n exception "x"\n}',
                     'test {\n sql "select $x"\n exception "x"\n}',
                     'test {\n sql "select 1"\n exception expected\n}',
                     'test {\n sql "select 1"\n sql "select 2"\n exception "x"\n}',
                     'test {\n if (condition) { sql "select 1"; exception "x" }\n}'):
            with self.subTest(text=text):
                self.assertEqual([], exception_test_clues(text, lambda _: True)['candidates'])

    def test_limits_and_relevance_are_applied_without_claiming_execution(self):
        text = '\n'.join('test {\n sql "select custom_value(1)"\n exception "x"\n}' for _ in range(10))
        result = exception_test_clues(text, lambda query: 'custom_value' in query)
        self.assertEqual(8, len(result['candidates']))
        self.assertTrue(result['truncated'])
        self.assertEqual([], exception_test_clues(text, lambda _: False)['candidates'])
        with self.assertRaises(ValueError):
            exception_test_clues(text, lambda _: True, limit=9)

    def test_error_pair_is_retained_deferred_not_admitted_as_a_test(self):
        from pathlib import Path
        from tests.test_localization_investigation import LocalizationInvestigationTest
        from cirrodata_skills.localization_investigation import investigate_run
        with tempfile.TemporaryDirectory() as directory:
            workspace, _ = LocalizationInvestigationTest().fixture(Path(directory), 'select custom_value(1)', {
                'src/value.cpp': 'int custom_value(int x) { return x; }',
                'regression-test/suites/functions/example.groovy': 'test {\n sql "select custom_value(1)"\n exception "x"\n}',
            })
            report = investigate_run(workspace, 'test-run')
            self.assertTrue(report['budget']['unreviewed_expected_exception_tests'])
            self.assertNotIn('regression-test/suites/functions/example.groovy', [r['path'] for r in report['files']])
            self.assertTrue(report['budget']['deferred_test_review'])
            self.assertEqual([], report['required_tests'])
