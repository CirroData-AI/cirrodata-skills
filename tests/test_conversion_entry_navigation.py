import tempfile
import unittest

from cirrodata_skills.conversion_entry_navigation import candidates, primary_calls
from tests import test_business_navigation as fixtures


FEATURES = {'operations': [{'id': 'type_conversion', 'calls': ['cast'],
                          'retrieval_priority': 0}], 'conversion_target_types': ['date']}


class ConversionEntryNavigationTest(unittest.TestCase):
    def anchor(self, path='native/entry.h'):
        return {'path': path, 'kind': 'function_execution', 'key': 'cast',
                'symbol': 'CAST', 'line': 2, 'blob_id': 'a' * 40}

    def definition(self, path='native/value.cpp'):
        return {'path': path, 'kind': 'function', 'name': 'CalendarValue::read_date_number',
                'line': 5, 'extraction_method': 'regex'}

    def test_exact_entry_can_continue_to_unique_indexed_definition_without_body_claim(self):
        row = self.definition()
        result, stats = candidates(FEATURES, [self.anchor()], {row['path']: [row]},
            {'native/entry.h': {'tokens': ['read_date_number']}, 'native/value.h': {}},
            {'native/entry.h': [{'literal_path': 'value.h', 'line': 1}]})
        self.assertIn(row['path'], result)
        self.assertEqual('not_verified', result[row['path']]['receiver_binding'])
        self.assertFalse(result[row['path']]['body_inspected'])
        self.assertEqual(0, stats['source_bytes_read'])
        self.assertEqual(0, stats['extra_index_reads'])

    def test_ambiguous_definition_comments_and_secondary_operation_do_not_gain_authority(self):
        one, two = self.definition(), self.definition('native/value.cc')
        result, stats = candidates(FEATURES, [self.anchor()], {one['path']: [one], two['path']: [two]},
            {'native/entry.h': {'tokens': ['read_date_number']}, 'native/value.h': {}},
            {'native/entry.h': [{'literal_path': 'value.h', 'line': 1}]})
        self.assertEqual(['native/entry.h'], list(result))
        self.assertEqual(2, stats['ambiguous_definitions'][0]['candidate_count'])
        secondary = {**FEATURES, 'operations': [{**FEATURES['operations'][0], 'retrieval_priority': 1}]}
        self.assertEqual([], primary_calls(secondary))
        self.assertEqual({}, candidates(secondary, [self.anchor()], {}, {})[0])
        # File tokens alone cannot create an operation entry or an exact edge.
        self.assertEqual({}, candidates(FEATURES, [], {one['path']: [one]},
            {'native/entry.h': {'tokens': ['read_date_number']}})[0])

    def test_candidates_are_bounded_and_test_filename_is_not_assertion_admission(self):
        anchors = [self.anchor(f'native/entry{i}.h') for i in range(6)]
        files = {f'regression-test/suites/x/test_cast_date_{i}.groovy': {'tokens': []}
                 for i in range(6)}
        result, stats = candidates(FEATURES, anchors, {}, files)
        self.assertTrue(stats['roots_truncated'])
        self.assertTrue(stats['tests_truncated'])
        self.assertEqual(8, len(result))
        self.assertTrue(all(not result[p]['required_test_authority'] for p in stats['test_paths']))

    def test_full_investigation_retains_unread_native_roots_and_reads_assertions_in_budget(self):
        sources = {
            'native/entry.h': '''#include "value.h"
struct Entry {
 static constexpr auto name = "CAST";
 void execute() { value.read_date_number(1); }
};
''' + ('// padding\n' * 7000),
            'native/value.cpp': 'bool CalendarValue::read_date_number(int x) { return x; }\n' + ('// padding\n' * 7000),
            'native/value.h': 'class CalendarValue { bool read_date_number(int x); };',
            'expressions/Cast.java': 'class Cast {\n Object value() { return null; }\n}',
            'regression-test/suites/x/test_cast_date.groovy': 'suite("probe") {\n qt_result "select cast(1 as date)"\n}\n',
            'regression-test/data/x/test_cast_date.out': '-- !result --\n1\n',
            'noise/Multicast.java': 'class Multicast {\n void castToDate() {}\n}',
        }
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Casting a number to date is wrong',
                'select cast(1 as date)', sources)
        by_path = {r['path']: r for r in report['files']}
        for path in ('native/entry.h', 'native/value.cpp'):
            self.assertIn(path, by_path)
            self.assertEqual('deferred_budget', by_path[path]['inspection_status'])
            self.assertEqual([], by_path[path]['implementation_evidence'])
        test = by_path['regression-test/suites/x/test_cast_date.groovy']
        self.assertEqual('bound_static', test['sql_assertion_evidence'][0]['golden']['status'])
        self.assertFalse(report['automatic_mutation_authorized'])
        self.assertEqual([], report['required_tests'])
        self.assertLessEqual(report['budget']['inspected_bytes'], 262144)
        self.assertEqual(65536, report['budget']['max_blob_bytes'])
        self.assertEqual(0, report['budget']['conversion_entry_navigation']['source_bytes_read'])

    def test_filename_only_test_without_golden_is_not_admitted(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Casting a number to date is wrong',
                'select cast(1 as date)', {
                    'native/entry.h': 'struct Entry { static constexpr auto name = "CAST"; };',
                    'regression-test/suites/x/test_cast_date.groovy': 'suite("probe") {\n sql "select 1"\n}\n',
                    'noise/entry.h': '// static constexpr auto name = "CAST";\nstruct Noise {};',
                })
        self.assertNotIn('regression-test/suites/x/test_cast_date.groovy', [r['path'] for r in report['files']])
        self.assertNotIn('noise/entry.h', report['budget']['conversion_entry_navigation']['roots'])


if __name__ == '__main__':
    unittest.main()
