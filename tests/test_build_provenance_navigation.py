import unittest

from cirrodata_skills.investigation_relations import comparison_links
from cirrodata_skills.relation_index import extract_anchors,resolve_anchors


class BuildProvenanceNavigationTest(unittest.TestCase):
    def anchors(self,text,files=None):
        return resolve_anchors(extract_anchors('cmake/CMakeLists.txt',text,'a'*40,complete=True),
                               indexed_files=files or {})

    def test_variable_reset_append_and_exclusion_preserve_source_provenance_not_active_membership(self):
        records=self.anchors('set(SOURCES old.cpp)\nset(SOURCES Worker.cpp)\n'
            'list(APPEND SOURCES Helper.cpp)\nif(ENABLE_FEATURE AND (NOT DISABLE_IT))\n'
            'list(REMOVE_ITEM SOURCES Worker.cpp)\nendif()\nadd_library(core_lib ${SOURCES})\n',
            {'cmake/old.cpp':'b'*40,'cmake/Worker.cpp':'c'*40,'cmake/Helper.cpp':'d'*40})
        use=next(r for r in records if r['kind']=='build_variable_reference')
        self.assertEqual(3,len(use['targets']))
        self.assertNotIn(1,{t['line'] for t in use['targets']})
        excluded=next(r for r in records if r['kind']=='build_source_exclusion')
        self.assertEqual(['cmake/Worker.cpp'],[t['path'] for t in excluded['targets']])
        self.assertIn('ENABLE_FEATURE',excluded['build_conditions'][0])
        self.assertEqual('not_evaluated',excluded['configuration_status'])
        chains=comparison_links(records)['chains']
        self.assertTrue(any(c['edges'][0]['kind']=='build_variable_reference' and
            c['edges'][1]['target_path']=='cmake/Helper.cpp' for c in chains))
        self.assertTrue(all(not c['root_cause_confirmed'] for c in chains))

    def test_recursive_git_glob_projects_only_explicit_root_and_exclusions_are_not_discarded(self):
        records=self.anchors('file(GLOB_RECURSE SOURCES CONFIGURE_DEPENDS ../src/*.cpp)\n'
            'list(REMOVE_ITEM SOURCES ${CMAKE_CURRENT_SOURCE_DIR}/../src/disabled.cpp)\n'
            'add_library(core_lib ${SOURCES})\n',
            {'src/Worker.cpp':'b'*40,'src/nested/Helper.cpp':'c'*40,'src/disabled.cpp':'d'*40,
             'elsewhere/Worker.cpp':'e'*40,'src/not_source.txt':'f'*40})
        glob=next(r for r in records if r['kind']=='build_source_pattern')
        self.assertEqual({'src/Worker.cpp','src/nested/Helper.cpp','src/disabled.cpp'},
                         {t['path'] for t in glob['targets']})
        self.assertTrue(all(t['kind']=='glob_source_candidate' for t in glob['targets']))
        self.assertTrue(any(r['kind']=='build_source_exclusion' and r['targets'] for r in records))
        self.assertTrue(any(c['edges'][1]['kind']=='build_source_pattern'
                            for c in comparison_links(records)['chains']))

    def test_glob_over_budget_opaque_mutation_future_definition_and_other_directory_are_unknown(self):
        records=self.anchors('file(GLOB_RECURSE SOURCES ../src/*.cpp)\n'
            'add_library(too_wide ${SOURCES})\nadd_library(future ${LATER})\nset(LATER Worker.cpp)\n'
            'set(UNKNOWN Worker.cpp CACHE STRING doc)\nadd_library(opaque ${UNKNOWN})\n'
            'function(make_files)\nset(HIDDEN Worker.cpp)\nendfunction()\nadd_library(hidden ${HIDDEN})\n',
            {f'src/File{i}.cpp':'b'*40 for i in range(65)})
        glob=next(r for r in records if r['kind']=='build_source_pattern')
        self.assertEqual([],glob['targets']);self.assertEqual('glob_pattern_exceeds_64_candidates',glob['target_gap'])
        for record in records:
            if record['kind']=='build_variable_reference' and record['symbol'] in ('future','opaque','hidden'):
                self.assertEqual([],record['targets'])
        self.assertTrue(any(r['kind']=='build_mapping_gap' for r in records))

    def test_comments_bracket_strings_and_nonrecursive_glob_do_not_manufacture_provenance(self):
        records=self.anchors('#[=[set(POISON wrong.cpp)]=]\nmessage("set(POISON wrong.cpp)")\n'
            'message([=[add_library(fake wrong.cpp)]=])\nfile(GLOB SOURCES ../src/*.cpp)\n'
            'add_library(actual ${SOURCES} ${MISSING})\n',
            {'src/Worker.cpp':'b'*40,'src/nested/Hidden.cpp':'c'*40,'cmake/wrong.cpp':'d'*40})
        self.assertNotIn('POISON',{r['symbol'] for r in records})
        self.assertNotIn('fake',{r['symbol'] for r in records})
        glob=next(r for r in records if r['kind']=='build_source_pattern')
        self.assertEqual(['src/Worker.cpp'],[t['path'] for t in glob['targets']])
        self.assertTrue(any(r.get('target_gap')=='variable_unavailable_or_opaque' for r in records))

    def test_variable_based_exclusion_is_not_relabelled_as_source_inclusion(self):
        records=self.anchors('set(REMOVED Worker.cpp)\nset(SOURCES Worker.cpp Helper.cpp)\n'
            'list(REMOVE_ITEM SOURCES ${REMOVED})\nadd_library(core_lib ${SOURCES})\n',
            {'cmake/Worker.cpp':'b'*40,'cmake/Helper.cpp':'c'*40})
        excluded=next(r for r in records if r.get('target_variable')=='REMOVED')
        self.assertEqual('source_exclusion',excluded['reference_role'])
        root=next(r for r in records if r.get('target_variable')=='SOURCES')
        self.assertEqual('source_values',root['reference_role'])
        self.assertEqual('REMOVED',excluded['targets'][0]['symbol'])


if __name__=='__main__':unittest.main()
