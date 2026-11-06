import unittest

from cirrodata_skills.relation_index import extract_anchors, resolve_anchors


class BuildTestNavigationTest(unittest.TestCase):
    def resolve(self, text):
        return resolve_anchors(extract_anchors('src/CMakeLists.txt', text, 'a' * 40, complete=True),
            indexed_files={'src/Worker.cpp': 'b' * 40, 'src/main.cpp': 'c' * 40,
                           'src/NotTested.cpp': 'd' * 40})

    def test_exact_test_executable_linked_target_and_source_keep_all_conditions_and_no_coverage_claim(self):
        records = self.resolve('add_library(worker Worker.cpp)\nadd_executable(worker_test main.cpp)\n'
            'if(ENABLE_TESTS)\ntarget_link_libraries(worker_test worker)\n'
            'add_test(NAME worker_case COMMAND worker_test)\nendif()\n'
            'add_library(unrelated NotTested.cpp)\n')
        links = [r for r in records if r['kind'] == 'build_test_source_candidate']
        self.assertEqual({'src/main.cpp', 'src/Worker.cpp'}, {r['targets'][0]['path'] for r in links})
        linked = next(r for r in links if r['targets'][0]['path'] == 'src/Worker.cpp')
        self.assertEqual(['worker_test', 'worker'], linked['via_targets'])
        self.assertIn('ENABLE_TESTS', linked['provenance_steps'][1]['build_conditions'][0])
        self.assertEqual('not_evaluated', linked['configuration_status'])
        self.assertEqual('not_evaluated', linked['test_coverage_status'])
        self.assertNotIn('src/NotTested.cpp', {r['targets'][0]['path'] for r in links})

    def test_source_variables_bind_exact_definitions_but_ambiguous_or_missing_targets_do_not_choose(self):
        records = self.resolve('set(SOURCES Worker.cpp)\nadd_executable(worker_test ${SOURCES})\n'
            'add_test(NAME worker_case COMMAND worker_test)\n')
        links = [r for r in records if r['kind'] == 'build_test_source_candidate']
        self.assertEqual(['src/Worker.cpp'], [r['targets'][0]['path'] for r in links])
        for text in ('add_test(NAME no_executable COMMAND missing)\n',
                     'add_executable(same Worker.cpp)\nadd_executable(same main.cpp)\n'
                     'add_test(NAME duplicated COMMAND same)\n'):
            self.assertFalse(any(r['kind'] == 'build_test_source_candidate' for r in self.resolve(text)))

    def test_static_exclusion_is_not_inclusion_and_fanout_is_explicitly_bounded(self):
        records = self.resolve('set(SOURCES Worker.cpp)\nlist(REMOVE_ITEM SOURCES NotTested.cpp)\n'
            'add_executable(worker_test ${SOURCES})\n' +
            '\n'.join(f'add_test(NAME test_{i} COMMAND worker_test)' for i in range(40)))
        links = [r for r in records if r['kind'] == 'build_test_source_candidate']
        self.assertEqual(32, len(links))
        self.assertTrue(all(r['targets'][0]['path'] == 'src/Worker.cpp' for r in links))


if __name__ == '__main__':
    unittest.main()
