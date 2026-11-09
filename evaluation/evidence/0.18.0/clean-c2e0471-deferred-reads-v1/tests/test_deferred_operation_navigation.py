import unittest
import tempfile
from unittest import mock

from cirrodata_skills.deferred_operation_navigation import deferred_operation_requests
from cirrodata_skills.investigation_hypotheses import schedule_hypotheses
from cirrodata_skills.qualification import QualificationError
from tests import test_business_navigation as business_tests


class DeferredOperationNavigationTest(unittest.TestCase):
    def test_test_paths_cannot_spend_production_operation_metadata_budget(self):
        from cirrodata_skills.localization_investigation import is_test
        large = '// padding\n' * 7000 + 'class DecimalCast { public Object castDate() { return null; } }\n'
        seen = []
        def requests(paths, *args, **kwargs):
            seen.extend(paths)
            return deferred_operation_requests(paths, *args, **kwargs)
        with tempfile.TemporaryDirectory() as directory, mock.patch(
                'cirrodata_skills.deferred_operation_navigation.deferred_operation_requests', side_effect=requests):
            report = business_tests.BusinessNavigationTest().report(directory, 'Decimal to date conversion is wrong',
                'SELECT CAST(x AS DATE);', {'src/DecimalCast.java': large, 'test/DecimalCastTest.java': large})
        self.assertIn('src/DecimalCast.java', seen)
        self.assertIn('test/DecimalCastTest.java', report['budget']['inspection_deferred'])
        self.assertTrue(all(not is_test(path) for path in seen))
        self.assertGreater(report['budget']['deferred_indexed_operations']['test_paths_excluded'], 0)

    def test_symbol_index_replacement_during_inspection_is_rejected(self):
        # Keep BusinessSymbols' earlier bound reader distinct from the final
        # dynamic revalidation and model a coherently replaced symbol index.
        from cirrodata_skills import business_navigation
        from cirrodata_skills.index_binding import validate_index
        def changed(*args, **kwargs):
            result = validate_index(*args, **kwargs)
            result['index_files_sha256']['symbols.jsonl'] = '0' * 64
            return result
        with tempfile.TemporaryDirectory() as directory, mock.patch(
                'cirrodata_skills.index_binding.validate_index', side_effect=changed):
            with self.assertRaisesRegex(QualificationError, 'symbol index changed'):
                business_tests.BusinessNavigationTest().report(directory, 'Wrong conversion', 'SELECT CAST(x AS DATE);', {})

    def fixture(self):
        path = 'engine/value_conversion.h'
        proposals = {path: {'operation_id': 'conversion', 'operation_tokens': ['convert', 'cast'],
            'retrieval_priority': 0, 'type_references': ['decimal', 'date']}}
        rows = {path: [{'name': name, 'line': i + 1, 'signature': f'struct {name} {{', 'extraction_method': 'regex'}
                       for i, name in enumerate(('ConvertValue', 'CastValue', 'Noise'))]}
        return path, proposals, rows

    def test_deferred_file_gets_two_exact_declaration_questions_not_a_body_claim(self):
        path, proposals, rows = self.fixture()
        requests, stats = deferred_operation_requests([path], proposals, rows, lambda p: 'a' * 40, budget=2)
        self.assertEqual(2, len(requests))
        self.assertEqual(0, stats['body_bytes_read'])
        schedule = schedule_hypotheses([], indexed_operations=requests)
        self.assertEqual(2, len(schedule['query_proposals']))
        self.assertTrue(all(q['question_kind'] == 'inspect_deferred_operation_declaration' for q in schedule['query_proposals']))
        self.assertTrue(all(not q['indexed_operation']['body_inspected'] for q in schedule['query_proposals']))
        self.assertTrue(all(not q['automatic_execution'] for q in schedule['query_proposals']))

    def test_auxiliary_cast_missing_type_context_and_prototypes_are_not_targets(self):
        path, proposals, rows = self.fixture()
        proposals[path]['retrieval_priority'] = 1
        requests, _ = deferred_operation_requests([path], proposals, rows, lambda p: self.fail('not a primary candidate'), budget=2)
        self.assertEqual([], requests)
        proposals[path]['retrieval_priority'] = 0
        proposals[path]['type_references'] = []
        requests, _ = deferred_operation_requests([path], proposals, rows, lambda p: self.fail('no typed evidence'), budget=2)
        self.assertEqual([], requests)
        proposals[path]['type_references'] = ['date']
        for row in rows[path]:
            row['signature'] = 'struct ' + row['name'] + ';'
        requests, _ = deferred_operation_requests([path], proposals, rows, lambda p: self.fail('only prototypes'), budget=2)
        self.assertEqual([], requests)

    def test_exhausted_shared_budget_is_retained_as_truncation(self):
        path, proposals, rows = self.fixture()
        requests, stats = deferred_operation_requests([path], proposals, rows, lambda p: self.fail('no lookup budget'), budget=0)
        self.assertEqual([], requests)
        self.assertTrue(stats['candidates_truncated'])
        self.assertEqual(0, stats['metadata_tree_lookups'])
