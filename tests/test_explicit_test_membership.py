import tempfile
from pathlib import Path
import unittest

from tests import test_localization_investigation as fixtures
from scripts.build_repo_index import build_index
from cirrodata_skills.relation_index import query_relations
from cirrodata_skills.test_registration_navigation import registrations


class ExplicitTestMembershipTest(unittest.TestCase):
    def test_exhausted_shared_navigation_budget_is_visible_without_reading_or_expanding(self):
        from cirrodata_skills.build_source_membership import explicit_memberships
        result,truncated=explicit_memberships(Path('/missing'),Path('/missing'),'a'*40,[],['be/test/Case.cpp'],limit=0)
        self.assertEqual([],result);self.assertTrue(truncated)
        with self.assertRaises(ValueError):
            explicit_memberships(Path('/missing'),Path('/missing'),'a'*40,[],[],limit=33)

    def test_single_explicit_test_file_has_bound_registration_without_expanding_large_glob(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            sources={f'be/test/cases/File{i}.cpp':'int noise() { return 0; }' for i in range(66)}
            path='be/test/cases/NumbersTest.cpp'
            sources.update({path:'TEST_F(Numbers, NullSafe) { EXPECT_TRUE(true); }',
                'be/test/CMakeLists.txt':'file(GLOB_RECURSE UT_FILES cases/*.cpp)\n'
                    'set(EXCLUDED cases/File0.cpp)\nlist(REMOVE_ITEM UT_FILES ${EXCLUDED})\n'
                    'add_executable(kernel_test ${UT_FILES})\n'})
            _,repo=fixtures.LocalizationInvestigationTest().fixture(root,'review '+path,sources)
            index=root/'index';summary=build_index(repo,index,512,False,[],True)
            hits,stats=query_relations(repo,index,summary['repository_binding']['head_sha'],[path])
            membership=next(r for r in hits if r['kind']=='build_explicit_file_membership')
            self.assertEqual('glob_pattern_exceeds_64_candidates',membership['whole_glob_gap'])
            self.assertEqual('single_explicit_file_not_glob_enumeration',membership['membership_basis'])
            self.assertEqual([path],[t['path'] for t in membership['targets']])
            self.assertEqual('Numbers.NullSafe',membership['registration_anchors'][0]['filter_candidate'])
            self.assertTrue(membership['exclusion_candidates'])
            self.assertEqual('EXCLUDED',membership['exclusion_candidates'][0]['target_variable'])
            self.assertEqual('not_evaluated',membership['test_coverage_status'])
            self.assertLessEqual(stats['navigation_expansion']['added_records'],32)
            self.assertFalse(stats['navigation_expansion']['automatic_selection'])

    def test_variable_and_literal_exclusions_remain_visible_for_the_exact_queried_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path='be/test/CaseTest.cpp'
            _,repo=fixtures.LocalizationInvestigationTest().fixture(root,'review '+path,{
                path:'TEST(Group, Case) {}', 'be/test/CMakeLists.txt':
                    'file(GLOB SOURCES *.cpp)\nset(OMIT CaseTest.cpp)\n'
                    'list(REMOVE_ITEM SOURCES ${OMIT})\nadd_executable(binary ${SOURCES})\n'})
            index=root/'index';summary=build_index(repo,index,512,False,[],True)
            hits,_=query_relations(repo,index,summary['repository_binding']['head_sha'],[path])
            record=next(r for r in hits if r['kind']=='build_explicit_file_membership')
            self.assertEqual('OMIT',record['matching_exclusion_candidates'][0]['target_variable'])
            self.assertEqual('not_evaluated',record['configuration_status'])

    def test_missing_unsafe_and_ambiguous_target_paths_do_not_create_membership(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path='be/test/Test.cpp'
            _,repo=fixtures.LocalizationInvestigationTest().fixture(root,'review tests',{
                path:'TEST(Example, Run) {}', 'be/test/CMakeLists.txt':
                    'add_executable(ambiguous Test.cpp)\nadd_executable(ambiguous Test.cpp)\n'})
            index=root/'index';summary=build_index(repo,index,512,False,[],True)
            for query in (path,'be/test/Missing.cpp','../be/test/Test.cpp','/be/test/Test.cpp'):
                hits,_=query_relations(repo,index,summary['repository_binding']['head_sha'],[query])
                self.assertFalse(any(r['kind']=='build_explicit_file_membership' for r in hits))

    def test_comments_strings_forward_macros_and_parameterized_filters_do_not_claim_execution(self):
        self.assertEqual([],registrations('// TEST_F(Fake, Case) {}\nconst char* x="TEST(Fake, Case) {}";\n'
            'auto x=R"xx(TEST(Fake, Case) {})xx";\nTEST(Fake, Forward);'))
        result=registrations('TEST_P(Group, Value) {}\nTEST_F(Group, Plain) {}')
        self.assertIsNone(result[0]['filter_candidate'])
        self.assertEqual('Group.Plain',result[1]['filter_candidate'])


if __name__=='__main__':unittest.main()
