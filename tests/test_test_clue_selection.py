import unittest

from cirrodata_skills.test_clue_selection import select_clues


def clue(path, kind='source', evidence='function_definition', priority=0):
    return {'path': path, 'kind': kind, 'blob_id': 'a' * 40,
            'operation_evidence': {'retrieval_priority': priority},
            'symbol_evidence': [{'kind': evidence, 'term': 'target'}]}


class TestClueSelectionTest(unittest.TestCase):
    def test_reference_and_preparation_cannot_displace_source(self):
        rows = [clue('src/A.java'), clue('src/B.java'),
                clue('test/Setup.java', 'test', 'assertion_reference', 1),
                clue('test/Reference.java', 'test', 'code_reference')]
        selected, deferred = select_clues(rows, 2)
        self.assertEqual(['src/A.java', 'src/B.java'], [r['path'] for r in selected])
        self.assertEqual(2, len(deferred))
        self.assertTrue(all(not r['required_test_authority'] for r in deferred))
        self.assertIn('lower_priority_preparation_operation', deferred[0]['reasons'])

    def test_bound_assertion_is_review_only_and_cannot_replace_only_source_slot(self):
        rows = [clue('src/A.java'), clue('src/B.java'), clue('test/A.java', 'test', 'assertion_reference')]
        selected, deferred = select_clues(rows, 2)
        self.assertEqual(['src/A.java', 'test/A.java'], [r['path'] for r in selected])
        self.assertEqual([], deferred)
        self.assertEqual('unreviewed', selected[-1]['test_clue_assessment']['defect_coverage'])
        self.assertEqual(['src/A.java'], [r['path'] for r in select_clues(rows, 1)[0]])

    def test_golden_must_be_bound_not_merely_present(self):
        source, test = clue('src/A.cpp'), clue('test/a.groovy', 'test', 'code_reference')
        test['sql_assertion_evidence'] = [{'golden': {'status': 'present'}}]
        self.assertEqual(1, len(select_clues([source, test], 2)[1]))
        test['sql_assertion_evidence'][0]['golden']['status'] = 'bound_static'
        selected, deferred = select_clues([source, test], 2)
        self.assertEqual(2, len(selected))
        self.assertEqual([], deferred)
        self.assertFalse(selected[1]['test_clue_assessment']['required_test_authority'])
