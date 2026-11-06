import json
from pathlib import Path
import tempfile
import unittest

from tests import test_localization_investigation as fixtures
from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.literal_dependency_navigation import relative_file
from cirrodata_skills.investigation_relations import comparison_links
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document
from cirrodata_skills.relation_index import extract_anchors, query_relations, resolve_anchors
from scripts.build_repo_index import build_index


ROOT = Path(__file__).resolve().parents[1]


class LiteralDependencyNavigationTest(unittest.TestCase):
    def anchors(self, sources, files=None):
        records = [record for path,text in sources.items()
                   for record in extract_anchors(path,text,'a'*40,complete=True)]
        return resolve_anchors(records, indexed_files=files)

    def test_proto_signature_links_only_local_literal_declarations_and_keeps_remote_unknown(self):
        records = self.anchors({'rpc/api.proto':
            'message TaskRequest {}\nmessage TaskReply {}\n'
            'service Worker {\n rpc run_task(TaskRequest) returns (TaskReply);\n'
            ' rpc remote_call(remote.OtherRequest) returns (MissingReply);\n}\n',
            'rpc/unimported.proto':'message OtherRequest {}\nmessage MissingReply {}\n'})
        refs = [r for r in records if r['kind']=='protocol_type_reference']
        local = [r for r in refs if r['symbol']=='run_task']
        self.assertEqual({'request','response'},{r['signature_role'] for r in local})
        self.assertEqual({'TaskRequest','TaskReply'},{r['targets'][0]['symbol'] for r in local})
        self.assertTrue(all(r['targets'][0]['path']=='rpc/api.proto' for r in local))
        remote = [r for r in refs if r['symbol']=='remote_call']
        self.assertTrue(all(r['resolution']=='unresolved' and r['targets']==[] for r in remote))
        self.assertTrue(all(r['semantic_resolution']=='not_evaluated' for r in refs))

    def test_proto_imports_resolve_exact_package_and_nested_type_not_unimported_basename(self):
        records = self.anchors({
            'rpc/api.proto':'package app;\nimport "types.proto";\n'
                'service Worker { rpc run_task(.wire.Task.Request) returns (wire.TaskReply);\n'
                'rpc unknown(TaskReply) returns (.other.TaskReply); }',
            'rpc/types.proto':'package wire; message Task { message Request {} } message TaskReply {}',
            'rpc/unimported.proto':'package other; message TaskReply {}',
            'elsewhere/types.proto':'package wire; message TaskReply {}',
        }, {'rpc/types.proto':'b'*40,'rpc/unimported.proto':'c'*40,'elsewhere/types.proto':'d'*40})
        refs = [r for r in records if r['kind']=='protocol_type_reference']
        known = [r for r in refs if r['symbol']=='run_task']
        self.assertEqual(2,len(known))
        self.assertTrue(all([t['path'] for t in r['targets']]==['rpc/types.proto'] for r in known))
        self.assertEqual({'Request','TaskReply'},{r['targets'][0]['symbol'] for r in known})
        self.assertTrue(all(r['targets']==[] for r in refs if r['symbol']=='unknown'))
        imports = [r for r in records if r['kind']=='protocol_import']
        self.assertEqual(['rpc/types.proto'],[t['path'] for r in imports for t in r['targets']])
        self.assertTrue(all(r['semantic_resolution']=='not_evaluated' for r in records))

    def test_proto_same_package_ambiguity_is_retained_and_public_imports_are_not_transitive(self):
        records = self.anchors({
            'rpc/api.proto':'package wire;\nimport "a.proto";\nimport "b.proto";\n'
                'service Worker { rpc run_task(TaskRequest) returns (HiddenReply); }',
            'rpc/a.proto':'package wire;\nimport public "hidden.proto";\nmessage TaskRequest {}',
            'rpc/b.proto':'package wire; message TaskRequest {}',
            'rpc/hidden.proto':'package wire; message HiddenReply {}',
        }, {p:'b'*40 for p in ('rpc/a.proto','rpc/b.proto','rpc/hidden.proto')})
        request = next(r for r in records if r['kind']=='protocol_type_reference' and r['signature_role']=='request')
        self.assertEqual(['rpc/a.proto','rpc/b.proto'],[t['path'] for t in request['targets']])
        response = next(r for r in records if r['kind']=='protocol_type_reference' and r['signature_role']=='response')
        self.assertEqual([],response['targets'])

    def test_thrift_include_alias_is_explicit_and_missing_search_roots_are_not_guessed(self):
        records = self.anchors({
            'rpc/api.thrift':'include "types.thrift"\ninclude "missing.thrift"\n'
                '// include "poison.thrift"\nconst string note = "include \\"poison.thrift\\"";\n'
                'service Worker {\n types.TaskReply run_task(1: types.TaskRequest request);\n'
                ' missing.OtherReply unknown(1: TaskRequest request);\n}',
            'rpc/types.thrift':'namespace cpp wire\nstruct TaskRequest {}\nstruct TaskReply {}',
            'elsewhere/missing.thrift':'struct OtherReply {}',
        }, {'rpc/types.thrift':'b'*40,'elsewhere/missing.thrift':'c'*40})
        refs = [r for r in records if r['kind']=='protocol_type_reference']
        self.assertTrue(all([t['path'] for t in r['targets']]==['rpc/types.thrift']
                            for r in refs if r['symbol']=='run_task'))
        self.assertTrue(all(not r['targets'] for r in refs if r['symbol']=='unknown'))
        self.assertEqual({'types','missing'},{r['symbol'] for r in records if r['kind']=='protocol_import'})

    def test_protocol_comments_strings_incomplete_and_generic_signatures_do_not_become_resolved(self):
        records = self.anchors({'rpc/api.thrift':
            'struct TaskRequest {}\nstruct TaskReply {}\n'
            '// service Fake { TaskReply fake_call(1: TaskRequest value); }\n'
            '# service HashFake { TaskReply hash_fake_call(1: TaskRequest value); }\n'
            '# struct HashPoison {}\n'
            'const string NOTE = "struct Poison {}";\n'
            'service Worker {\n TaskReply run_task(1: TaskRequest request);\n'
            ' i64 count_items(1: i32 amount);\n list<TaskReply> generic_call(1:list<TaskRequest> requests);\n}\n',
            'rpc/broken.proto':'service Broken { rpc missing(Request) returns (Reply);'})
        self.assertNotIn('Fake',{r['symbol'] for r in records})
        self.assertNotIn('Poison',{r['symbol'] for r in records})
        self.assertNotIn('HashFake',{r['symbol'] for r in records})
        self.assertNotIn('HashPoison',{r['symbol'] for r in records})
        refs = [r for r in records if r['kind']=='protocol_type_reference']
        self.assertEqual({'run_task'},{r['symbol'] for r in refs})
        self.assertEqual(2,len(refs))
        gaps = [r for r in records if r['kind']=='protocol_mapping_gap']
        self.assertEqual({'incomplete_service_body','generic_signature_not_resolved'}, {r['reason'] for r in gaps})
        self.assertTrue(all(r['targets']==[] for r in gaps))

    def test_literal_build_sources_keep_variables_missing_files_and_external_paths_unresolved(self):
        records = self.anchors({'build/CMakeLists.txt':
            '# add_library(fake_target ../src/Poison.cpp)\n'
            'add_library(kernel_lib STATIC ../src/Worker.cpp ${EXTRA_SOURCES} missing.cpp)\n'
            'target_sources(kernel_lib PRIVATE /outside.cpp)\n'},
            {'src/Worker.cpp':'b'*40, 'other/missing.cpp':'c'*40})
        refs = [r for r in records if r['kind']=='build_file_reference']
        actual = next(r for r in refs if r['literal_path']=='../src/Worker.cpp')
        self.assertEqual(['src/Worker.cpp'],[t['path'] for t in actual['targets']])
        self.assertEqual('b'*40,actual['targets'][0]['blob_id'])
        self.assertTrue(all(r['targets']==[] for r in refs if r is not actual))
        self.assertNotIn('fake_target',{r['key'] for r in records})
        self.assertTrue(any(r['kind']=='build_mapping_gap' and r['resolution']=='unresolved' for r in records))

    def test_literal_test_and_link_targets_form_exact_source_chains_without_cross_directory_guess(self):
        records = self.anchors({
            'src/CMakeLists.txt':'add_library(kernel_lib Worker.cpp)\n'
                'add_executable(kernel_test WorkerTest.cpp)\n'
                'target_link_libraries(kernel_test PRIVATE kernel_lib foreign_lib ${DYNAMIC})\n'
                'add_test(NAME check_worker COMMAND kernel_test --flag)\n'
                'add_test(NAME check_dynamic COMMAND $<TARGET_FILE:kernel_test>)\n',
            'other/CMakeLists.txt':'add_library(foreign_lib Other.cpp)\n',
        }, {'src/Worker.cpp':'b'*40,'src/WorkerTest.cpp':'c'*40,'other/Other.cpp':'d'*40})
        linked = next(r for r in records if r['kind']=='build_target_reference' and r['target_key']=='kernel_lib')
        self.assertEqual(['src/CMakeLists.txt'],[t['path'] for t in linked['targets']])
        foreign = next(r for r in records if r['kind']=='build_target_reference' and r['target_key']=='foreign_lib')
        self.assertEqual([],foreign['targets'])
        test = next(r for r in records if r['kind']=='build_test_reference')
        self.assertEqual('kernel_test',test['targets'][0]['symbol'])
        links = comparison_links(records)
        chains = links['chains']
        self.assertTrue(any(c['edges'][0]['kind']=='build_target_reference'
                            and c['edges'][1]['target_path']=='src/Worker.cpp' for c in chains))
        self.assertTrue(any(c['edges'][0]['kind']=='build_test_reference'
                            and c['edges'][1]['target_path']=='src/WorkerTest.cpp' for c in chains))
        self.assertTrue(all(not c['automatic_selection'] and not c['root_cause_confirmed'] for c in chains))
        self.assertTrue(any(r['kind']=='build_mapping_gap' for r in records))

    def test_quoted_test_include_is_not_a_search_root_guess_or_assertion_proof(self):
        records = self.anchors({'tests/WorkerTest.cpp':
            '#include "../src/Worker.h"\n#include "Worker.h"\n#include <System.h>\n'
            '// #include "Poison.h"\n'}, {'src/Worker.h':'b'*40, 'elsewhere/Worker.h':'c'*40})
        self.assertEqual(2,len(records))
        self.assertTrue(all(r['kind']=='test_include' for r in records))
        linked = next(r for r in records if r['literal_path']=='../src/Worker.h')
        self.assertEqual(['src/Worker.h'],[t['path'] for t in linked['targets']])
        self.assertEqual([],next(r for r in records if r['literal_path']=='Worker.h')['targets'])
        self.assertTrue(all(r['semantic_resolution']=='not_evaluated' for r in records))
        for value in ('/absolute.h','../../../outside.h','${ROOT}/Worker.h','*.h','a\\b.h'):
            self.assertIsNone(relative_file('tests/WorkerTest.cpp',value))

    def test_build_and_include_text_inside_literals_and_block_comments_cannot_create_links(self):
        records = self.anchors({'cmake/CMakeLists.txt':
            '#[=[\nadd_library(hidden ../src/Poison.cpp)\n]=]\n'
            'message("add_library(also_hidden ../src/Poison.cpp)")\n'
            'message([=[add_library(bracket_hidden ../src/Poison.cpp)]=])\n'
            'add_library("kernel_lib" "../src/Worker.cpp")\n',
            'tests/WorkerTest.cpp':
            'const char* note = R"note(first "+\n#include "../src/Poison.h"\n)note";\n'
            '#include "../src/Worker.h"\n'},
            {'src/Poison.cpp':'b'*40,'src/Poison.h':'b'*40,'src/Worker.cpp':'c'*40,'src/Worker.h':'c'*40})
        build = [r for r in records if r['kind']=='build_file_reference']
        includes = [r for r in records if r['kind']=='test_include']
        self.assertEqual(['kernel_lib'],[r['key'] for r in build])
        self.assertEqual(['src/Worker.cpp'],[t['path'] for r in build for t in r['targets']])
        self.assertEqual(['src/Worker.h'],[t['path'] for r in includes for t in r['targets']])

    def test_real_shared_index_and_investigation_consume_literal_proto_anchors_without_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace,repo = fixtures.LocalizationInvestigationTest().fixture(root,'run_task() returns wrong response',{
                'rpc/api.proto':'message TaskRequest {}\nmessage TaskReply {}\n'
                    'service Worker {\n rpc run_task(TaskRequest) returns (TaskReply);\n}\n',
                'rpc/other.proto':'message TaskReply {}\n',
            })
            index = root/'index'; build_index(repo,index,512,False,[],True)
            binding = validate_index(repo,index)
            hits,_ = query_relations(repo,index,binding['head_sha'],['run_task'])
            self.assertEqual(2,len(hits))
            self.assertTrue(all(t['path']=='rpc/api.proto' for h in hits for t in h['targets']))
            report = investigate_run(workspace,'test-run',relation_index=index)
            self.assertIn('rpc/api.proto',{f['path'] for f in report['files']})
            self.assertNotIn('rpc/other.proto',{f['path'] for f in report['files']})
            schedule = report['budget']['hypothesis_schedule']
            self.assertTrue(any('distinguishing_relation' in q for q in schedule['query_proposals']))
            self.assertLessEqual(len(schedule['query_proposals']),8)
            self.assertEqual([],report['allowed_files'])
            self.assertEqual([],report['required_tests'])
            self.assertFalse(report['automatic_mutation_authorized'])
            path = root/'report.json'; path.write_text(json.dumps(report))
            validate_document(ROOT,path,'localization-investigation-v2.schema.json')

    def test_shared_index_exposes_cross_file_signature_and_literal_build_consumers(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'run_task() returns wrong response',{
                'rpc/api.proto':'package wire;\nimport "../types/messages.proto";\n'
                    'service Worker { rpc run_task(TaskRequest) returns (TaskReply); }',
                'types/messages.proto':'package wire; message TaskRequest {} message TaskReply {}',
                'cmake/CMakeLists.txt':'add_library(kernel_lib ../src/Worker.cpp)\n'
                    'add_executable(kernel_test ../tests/WorkerTest.cpp)\n'
                    'target_link_libraries(kernel_test kernel_lib)\n'
                    'add_test(NAME check_worker COMMAND kernel_test)\n',
                'src/Worker.cpp':'int worker() { return 0; }',
                'tests/WorkerTest.cpp':'int main() { return 0; }',
            })
            index=root/'index';build_index(repo,index,512,False,[],True)
            binding=validate_index(repo,index)
            refs,_=query_relations(repo,index,binding['head_sha'],['TaskRequest'])
            self.assertTrue(any(r['kind']=='protocol_type_reference' and
                r['match_basis']=='explicit_reference_target' and r['targets'][0]['path']=='types/messages.proto'
                for r in refs))
            build,_=query_relations(repo,index,binding['head_sha'],['kernel_lib','kernel_test'])
            self.assertTrue(any(r['kind']=='build_test_reference' and r['match_basis']=='explicit_reference_target'
                                for r in build))
            self.assertTrue(comparison_links(build)['chains'])
            report=investigate_run(workspace,'test-run',relation_index=index)
            self.assertIn('types/messages.proto',{f['path'] for f in report['files']})
            self.assertTrue(any(e['target_path']=='types/messages.proto'
                for e in report['budget']['hypothesis_schedule']['relation_review']['edges']))
            self.assertEqual([],report['allowed_files'])
            self.assertEqual([],report['required_tests'])

    def test_literal_build_and_test_relationships_share_index_with_visible_gaps(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _,repo = fixtures.LocalizationInvestigationTest().fixture(root,'kernel_lib build failure',{
                'cmake/CMakeLists.txt':'add_library(kernel_lib ../src/Worker.cpp ${OPTIONAL_SOURCES})\n',
                'src/Worker.cpp':'#include "Worker.h"\nint worker(int value) { return value; }\n',
                'src/Worker.h':'int worker(int);\n',
                'tests/WorkerTest.cpp':'#include "../src/Worker.h"\nassert(worker(0)==0);\n',
            })
            index = root/'index'; build_index(repo,index,512,False,[],True)
            binding = validate_index(repo,index)
            build,gaps = query_relations(repo,index,binding['head_sha'],['kernel_lib'])
            self.assertEqual(['src/Worker.cpp'],[t['path'] for h in build for t in h['targets']])
            self.assertGreaterEqual(gaps['navigation_gaps'],1)
            includes,_ = query_relations(repo,index,binding['head_sha'],['worker'])
            self.assertIn('test_include',{h['kind'] for h in includes})
            self.assertTrue(all(h['semantic_resolution']=='not_evaluated' for h in includes))


if __name__ == '__main__':
    unittest.main()
