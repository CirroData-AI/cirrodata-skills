import hashlib
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.relation_index import extract_anchors, resolve_anchors, query_relations, guard_query_matches
from cirrodata_skills.investigation_relations import comparison_links, duty_checks
from cirrodata_skills.localization_investigation import investigate_run
from scripts.build_repo_index import build_index
from tests import test_localization_investigation as fixtures


def blob(text):
    raw = text.encode()
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


HANDLER = '''package web;
import infra.Settings;
import service.Reader;
public class Endpoint {
 private final Reader reader;
 @GetMapping("/api/value/{id}")
 public Object value() {
   if (Settings.allow_read) { return this.reader.read(); }
   return null;
 }
}
'''
SETTINGS = 'package infra; public class Settings { public static boolean allow_read = true; }'
READER = 'package service; public class Reader { public Object read() { return null; } }'


class JavaMemberNavigationTest(unittest.TestCase):
    def resolved(self, handler=HANDLER, reader=READER, settings=SETTINGS):
        sources = {'web/Endpoint.java':handler,'infra/Settings.java':settings,'service/Reader.java':reader}
        records = [r for path,text in sources.items() for r in extract_anchors(path,text,blob(text),complete=True)]
        calls=[]
        def read(path, remaining):
            calls.append(path)
            self.assertLessEqual(len(sources[path].encode()),remaining)
            return sources[path]
        return resolve_anchors(records,source_reader=read),calls

    def test_exact_import_guard_and_http_return_link_to_actual_declarations(self):
        records,calls = self.resolved()
        guard = next(r for r in records if r['kind']=='java_guard_field_reference')
        delegate = next(r for r in records if r['kind']=='http_member_delegation')
        self.assertEqual(['allow_read'],[t['symbol'] for t in guard['targets']])
        self.assertEqual(['infra/Settings.java'],[t['path'] for t in guard['targets']])
        self.assertEqual(['read'],[t['symbol'] for t in delegate['targets']])
        self.assertEqual(['service/Reader.java'],[t['path'] for t in delegate['targets']])
        self.assertEqual({'infra/Settings.java','service/Reader.java'},set(calls))
        self.assertTrue(all(r['semantic_resolution']=='not_evaluated' for r in records))
        linked = comparison_links([guard,delegate])
        self.assertEqual(2,len(linked['edges']))
        self.assertTrue(all(not r['root_cause_confirmed'] for r in linked['edges']))
        member=next(r for r in linked['edges'] if r['kind']=='http_member_delegation')
        self.assertEqual('declared_field',member['receiver_kind'])
        self.assertEqual('value',member['handler_symbol'])
        self.assertEqual('service.Reader',member['target_qualified_name'])
        self.assertIn('do_not_treat_declared_type_as_runtime_dispatch', duty_checks('http_member_delegation'))

    def test_missing_import_shadowing_interfaces_and_wrong_blob_stay_unresolved(self):
        for handler,reader in [
            (HANDLER.replace('import service.Reader;',''),READER),
            (HANDLER.replace('value()', 'value(Reader reader)').replace('this.reader','reader'),READER),
            (HANDLER, 'package service; public interface Reader { Object read(); }')]:
            records,_ = self.resolved(handler,reader)
            self.assertEqual([],next(r for r in records if r['kind']=='http_member_delegation')['targets'])
        records,_ = self.resolved(HANDLER.replace('value()', 'value(Settings Settings)'))
        self.assertEqual([],next(r for r in records if r['kind']=='java_guard_field_reference')['targets'])
        all_records = extract_anchors('Endpoint.java',HANDLER,blob(HANDLER),complete=True)
        all_records += extract_anchors('Reader.java',READER,'0'*40,complete=True)
        wrong = resolve_anchors(all_records,source_reader=lambda _,remaining:READER)
        self.assertEqual([],next(r for r in wrong if r['kind']=='http_member_delegation')['targets'])

    def test_same_named_other_package_comments_strings_and_overloads_do_not_choose_owner(self):
        overloads=READER.replace('public Object read()', 'public Object read(int n)')
        overloads=overloads[:-1]+' public Object read(String s) { return null; } }'
        records,_ = self.resolved(reader=overloads)
        self.assertEqual(2,len(next(r for r in records if r['kind']=='http_member_delegation')['targets']))
        target=next(r for r in records if r['kind']=='java_type_definition' and r['symbol']=='Reader')
        misleading={**target,'qualified_name':'other.Reader','path':'other/Reader.java'}
        pending=extract_anchors('web/Endpoint.java',HANDLER,blob(HANDLER),complete=True)+[misleading]
        self.assertEqual([],next(r for r in resolve_anchors(pending,source_reader=lambda _,remaining:READER)
                                 if r['kind']=='http_member_delegation')['targets'])
        fake='class Noise { String x="if (infra.Settings.allow_read) return this.reader.read();"; /* if (infra.Settings.allow_read) {} */ }'
        self.assertFalse(any(r['kind'] in ('java_guard_field_reference','http_member_delegation')
                             for r in extract_anchors('Noise.java',fake,blob(fake),complete=True)))

    def test_reference_budget_is_explicit_and_shared_target_is_read_once(self):
        handler=HANDLER.replace('if (Settings.allow_read)', 'if ('+' && '.join(['Settings.allow_read']*10)+')')
        records,calls=self.resolved(handler)
        self.assertTrue(any(r['kind']=='java_member_gap' for r in records))
        self.assertEqual(1,calls.count('infra/Settings.java'))

    def test_plain_task_word_does_not_become_member_navigation(self):
        ordinary={'referenced_member':'LOAD','target_qualified_name':'auth.Permissions','key':'load'}
        self.assertEqual([],guard_query_matches(ordinary,{'load'}))
        self.assertEqual(['permissions.load'],guard_query_matches(ordinary,{'permissions.load'}))
        self.assertEqual(['auth.permissions.load'],guard_query_matches(ordinary,{'auth.permissions.load'}))
        compound={**ordinary,'referenced_member':'allow_read','key':'allow_read'}
        self.assertEqual(['allow_read'],guard_query_matches(compound,{'allow_read'}))
        self.assertEqual([],guard_query_matches(compound,{'allow','read'}))

    def test_explicit_static_calls_resolve_only_static_definitions(self):
        handler=HANDLER.replace('return this.reader.read()', 'return Reader.read()')
        records,_=self.resolved(handler,READER.replace('public Object read()', 'public static Object read()'))
        self.assertEqual(1,len(next(r for r in records if r['kind']=='http_member_delegation')['targets']))
        records,_=self.resolved(handler)
        self.assertEqual([],next(r for r in records if r['kind']=='http_member_delegation')['targets'])

    def test_guard_scan_cannot_starve_http_target_read_budget(self):
        sources={'web/Endpoint.java':HANDLER,'service/Reader.java':READER}
        for n in range(70):
            sources[f'guard/G{n}.java']=f'package guard; public class G{n} {{ public static boolean flag=true; }}'
            sources[f'use/U{n}.java']=f'package use; import guard.G{n}; class U{n} {{ void run() {{ if (G{n}.flag) {{}} }} }}'
        records=[r for p,t in sources.items() for r in extract_anchors(p,t,blob(t),complete=True)]
        stats={};resolved=resolve_anchors(records,source_reader=lambda p,remaining:sources.get(p),navigation_stats=stats)
        self.assertTrue(next(r for r in resolved if r['kind']=='http_member_delegation')['targets'])
        self.assertEqual(64,stats['target_files_attempted'])
        self.assertLessEqual(stats['target_source_bytes'],stats['target_source_byte_limit'])

    def test_unsafe_target_paths_are_rejected_before_source_reader(self):
        records=extract_anchors('web/Endpoint.java',HANDLER,blob(HANDLER),complete=True)
        types=extract_anchors('unsafe.java',READER,blob(READER),complete=True)
        for path in ('/private/secret.java','../secret.java','a/../../secret.java'):
            calls=[]
            unsafe=[{**r,'path':path} for r in types]
            resolved=resolve_anchors(records+unsafe,source_reader=lambda p,remaining:calls.append(p))
            self.assertEqual([],calls)
            self.assertEqual([],next(r for r in resolved if r['kind']=='http_member_delegation')['targets'])

    def test_remaining_source_budget_is_passed_before_read_and_bad_reader_rejected(self):
        from cirrodata_skills.java_member_navigation import MemberTargets
        record={'kind':'http_member_delegation','target_qualified_name':'service.Reader',
                'referenced_member':'read','receiver_kind':'declared_field'}
        targets=[{'path':'Reader.java','blob_id':blob(READER),'qualified_name':'service.Reader'}]
        reads=[]
        bounded=MemberTargets(lambda path,remaining: reads.append(remaining))
        bounded.source_bytes=8*1024*1024-1
        self.assertEqual([],bounded.targets(record,targets))
        self.assertEqual([1],reads)
        self.assertEqual([],bounded.targets(record,targets))
        self.assertEqual([1],reads)
        bad=MemberTargets(lambda path,remaining: READER)
        bad.source_bytes=8*1024*1024-1
        with self.assertRaisesRegex(ValueError,'exceeded remaining byte budget'):
            bad.targets(record,targets)

    def test_shared_index_and_investigation_use_exact_targets_without_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(Path(tmp),
                'GET /api/value/7 returns values even when allow_read is disabled',
                {'web/Endpoint.java':HANDLER,'infra/Settings.java':SETTINGS,'service/Reader.java':READER})
            index=Path(tmp)/'index'
            summary=build_index(repo,index,512,False,[],True)
            relations,_=query_relations(repo,index,summary['repository_binding']['head_sha'],['/api/value/7','allow_read'])
            self.assertTrue(any(r['kind']=='http_member_delegation' and r['targets'] for r in relations))
            self.assertEqual(2,summary['member_navigation']['target_files_attempted'])
            report=investigate_run(workspace,'test-run',relation_index=index)
            self.assertEqual([],report['allowed_files'])
            self.assertEqual([],report['required_tests'])
            self.assertFalse(report['automatic_mutation_authorized'])
            schedule=report['budget']['hypothesis_schedule']
            self.assertLessEqual(len(schedule['query_proposals']),8)
            self.assertTrue(all(not q['automatic_execution'] for q in schedule['query_proposals']))


if __name__ == '__main__':
    unittest.main()
