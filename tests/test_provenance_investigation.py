import json
from pathlib import Path
import tempfile
import unittest

from tests import test_localization_investigation as fixtures
from tests.test_rpc_implementation_navigation import PROTO,HEADER,BODY
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.relation_index import query_relations
from cirrodata_skills.relation_query_navigation import continue_anchors
from cirrodata_skills.investigation_relations import comparison_links
from scripts.build_repo_index import build_index

ROOT=Path(__file__).resolve().parents[1]


class ProvenanceInvestigationTest(unittest.TestCase):
    def test_protocol_to_body_is_consumed_by_shared_index_and_investigation_without_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'run_task returns wrong response',{
                'idl/api.proto':PROTO,'include/handler.h':HEADER,'src/handler.cpp':BODY,
                'wrong/foreign.h':HEADER.replace('namespace wire','namespace foreign'),
            })
            index=root/'index';build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            self.assertTrue({'idl/api.proto','include/handler.h','src/handler.cpp'}<={f['path'] for f in report['files']})
            chains=report['budget']['hypothesis_schedule']['relation_review']['chains']
            self.assertTrue(any(c['edges'][0]['kind']=='protocol_rpc_method' and
                                c['edges'][1]['target_path']=='src/handler.cpp' for c in chains))
            self.assertFalse(report['automatic_mutation_authorized'])
            self.assertEqual([],report['allowed_files']);self.assertEqual([],report['required_tests'])
            target=root/'report.json';target.write_text(json.dumps(report))
            validate_document(ROOT,target,'localization-investigation-v2.schema.json')
            report['relation_binding']['navigation_expansion']['additional_depth']=2
            target.write_text(json.dumps(report))
            with self.assertRaises(QualificationError):validate_document(ROOT,target,'localization-investigation-v2.schema.json')
            del report['relation_binding']['navigation_expansion']
            target.write_text(json.dumps(report))
            validate_document(ROOT,target,'localization-investigation-v2.schema.json')

    def test_variable_glob_chain_reaches_source_but_does_not_claim_configured_test_membership(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'core_lib build failure',{
                'cmake/CMakeLists.txt':'file(GLOB_RECURSE SOURCES ../src/*.cpp)\n'
                    'if(DISABLE_WORKER)\nlist(REMOVE_ITEM SOURCES ../src/Worker.cpp)\nendif()\n'
                    'add_library(core_lib ${SOURCES})\n',
                'src/Worker.cpp':'int worker() { return 0; }',
                'elsewhere/Unrelated.cpp':'int unrelated() { return 1; }',
            })
            index=root/'index';summary=build_index(repo,index,512,False,[],True)
            hits,stats=query_relations(repo,index,summary['repository_binding']['head_sha'],['core_lib'])
            self.assertTrue(any(h['kind']=='build_source_pattern' and h['match_basis']=='explicit_bound_anchor_continuation'
                                for h in hits))
            self.assertLessEqual(stats['navigation_expansion']['added_records'],32)
            report=investigate_run(workspace,'test-run',relation_index=index)
            self.assertIn('src/Worker.cpp',{f['path'] for f in report['files']})
            self.assertNotIn('elsewhere/Unrelated.cpp',{f['path'] for f in report['files']})
            edges=report['budget']['hypothesis_schedule']['relation_review']['edges']
            self.assertTrue(any(e['kind']=='build_source_exclusion' and e['build_conditions'] for e in edges))
            self.assertTrue(all(e['configuration_status']=='not_evaluated' for e in edges if 'configuration_status' in e))
            self.assertEqual([],report['required_tests']);self.assertEqual([],report['allowed_files'])

    def test_continuation_requires_exact_typed_anchor_and_has_a_visible_nonrecursive_budget(self):
        def record(symbol,offset,kind='build_variable_reference',targets=None):
            return dict(path='cmake/CMakeLists.txt',blob_id='a'*40,line=offset+1,byte_offset=offset,
                        symbol=symbol,kind=kind,key=symbol.lower(),targets=targets or [])
        middle=record('SOURCES',10,'build_variable_definition')
        records=[middle]+[dict(record('SOURCES',10,'build_variable_file_reference'),literal_path=f'file{i}.cpp') for i in range(33)]
        root=dict(record('core_lib',20,targets=[middle]),query_matches=['core_lib'],match_basis='exact_anchor')
        result,stats=continue_anchors(records,[root])
        self.assertEqual(32,stats['added_records']);self.assertTrue(stats['truncated'])
        self.assertEqual(33,len(result))
        other=dict(middle,blob_id='b'*40)
        self.assertEqual(0,continue_anchors(records,[dict(root,targets=[other])])[1]['added_records'])
        self.assertEqual(0,continue_anchors(records,[dict(root,targets=[dict(middle,kind='literal_file_target')])])[1]['added_records'])

    def test_glob_fanout_does_not_displace_the_parent_link_from_the_existing_edge_budget(self):
        from cirrodata_skills.relation_index import extract_anchors,resolve_anchors
        records=resolve_anchors(extract_anchors('cmake/CMakeLists.txt',
            'file(GLOB_RECURSE SOURCES ../src/*.cpp)\nadd_library(core_lib ${SOURCES})\n',
            'a'*40,complete=True),indexed_files={f'src/File{i}.cpp':'b'*40 for i in range(40)})
        hits=[dict(r,query_matches=['core_lib'],match_basis='exact_anchor') for r in records if r['key']=='core_lib']
        expanded,_=continue_anchors(records,hits)
        links=comparison_links(expanded)
        self.assertEqual(32,len(links['edges']))
        self.assertTrue(links['edges_truncated'])
        self.assertEqual('build_variable_reference',links['edges'][0]['kind'])
        self.assertTrue(links['chains'])
        self.assertEqual(16,len(links['chains']))


if __name__=='__main__':unittest.main()
