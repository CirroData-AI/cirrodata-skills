import json
import copy
import tempfile
import unittest
from pathlib import Path

from tests import test_localization_investigation as fixtures
from cirrodata_skills.relation_index import extract_anchors, resolve_anchors, query_relations
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.investigation_hypotheses import schedule_hypotheses
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from cirrodata_skills.investigation_relations import comparison_links
from scripts.build_repo_index import build_index
from cirrodata_skills.qualification import validate_document, QualificationError


class JavaRelationInvestigationTest(unittest.TestCase):
    def anchors(self, sources):
        return resolve_anchors([anchor for path,text in sources.items()
                                for anchor in extract_anchors(path,text,'a'*40,complete=True)])

    def test_literal_java_route_prefix_method_and_explicit_imported_base(self):
        sources={
            'web/Endpoint.java':'package api; import shared.Guard;\n@RequestMapping("/api/widgets")\n'
                'public class Endpoint extends Guard {\n@GetMapping(path="/{id}")\npublic Result read() { return lookup(); }\n}',
            'auth/Guard.java':'package shared; public class Guard {}',
            'unrelated/Guard.java':'package elsewhere; public class Guard {}',
        }
        records=self.anchors(sources)
        route=next(r for r in records if r['kind']=='http_route')
        self.assertEqual('/api/widgets/{id}',route['key'])
        self.assertEqual('read',route['symbol'])
        self.assertEqual('api.Endpoint',route['owner_type'])
        self.assertEqual(['auth/Guard.java'],[r['path'] for r in route['targets']])
        self.assertTrue(all(r['semantic_resolution']=='not_evaluated' for r in records))
        self.assertEqual(1,len([r for r in records if r['kind']=='java_inheritance']))

    def test_ambiguous_and_missing_bases_are_retained_not_resolved_by_basename(self):
        records=self.anchors({
            'one/Web.java':'class Web extends Guard { @GetMapping("/api/x") public int get() { return 0; } }',
            'a/Guard.java':'package a; class Guard {}',
            'b/Guard.java':'package b; class Guard {}',
            'other/Missing.java':'class Missing extends Absent {}',
        })
        route=next(r for r in records if r['kind']=='http_route')
        self.assertEqual({'a/Guard.java','b/Guard.java'},{r['path'] for r in route['targets']})
        missing=next(r for r in records if r['kind']=='java_inheritance' and r['symbol']=='Missing')
        self.assertEqual('unresolved',missing['resolution'])
        self.assertEqual([],missing['targets'])

    def test_dynamic_mapping_strings_and_other_class_prefixes_cannot_create_routes(self):
        records=self.anchors({
            'Web.java':'@RequestMapping(PREFIX) class Web { @GetMapping("/api/x") public int read() { return 1; } }\n'
                '@RequestMapping("/api/first") class First { @GetMapping("/ok") public int read() { return 1; } }\n'
                'class Second { String fake = "@GetMapping(\\"/api/fake\\")"; '
                '// @GetMapping("/api/comment")\n@GetMapping("/api/second") public int read() { return 1; } }',
        })
        routes={r['key'] for r in records if r['kind']=='http_route'}
        self.assertEqual({'/api/first/ok','/api/second'},routes)
        self.assertTrue(any(r['kind']=='java_mapping_gap' for r in records))

    def test_array_routes_and_unicode_offsets_remain_literal(self):
        text='// 中文\n@RequestMapping({"/api/a", "/api/b"}) class Web {\n' \
             '@PostMapping(path={"/{id}","/all"}) public int read() { return 1; } }'
        records=self.anchors({'Web.java':text})
        routes=[r for r in records if r['kind']=='http_route']
        self.assertEqual({'/api/a/{id}','/api/a/all','/api/b/{id}','/api/b/all'},{r['key'] for r in routes})
        self.assertTrue(all(text.encode()[r['byte_offset']:].startswith(b'@PostMapping') for r in routes))

    def test_explicit_cross_group_links_generate_distinct_bounded_questions(self):
        def item(path,symbol):
            return {'path':path,'blob_id':'a'*40,'kind':'source',
                    'symbol_evidence':[{'term':symbol,'kind':'type_definition','line':1}]}
        files=[item('api/Web.java','read'),item('shared/Guard.java','Guard'),item('noise/Else.java','elsewhere')]
        requests=[{'path':item['path'],'blob_id':item['blob_id'],'request':{'fragments':[
            {'path':item['path'],'offset':0,'length':100,'terms':[item['symbol_evidence'][0]['term']]}]}} for item in files]
        relations=[{'path':'api/Web.java','blob_id':'a'*40,'symbol':'read','kind':'http_route','line':1,
                    'resolution':'lexical_candidates','targets':[{'path':'shared/Guard.java','blob_id':'a'*40,'symbol':'Guard','line':1}]}]
        report=schedule_hypotheses(files,source_requests=requests,relations=relations)
        self.assertEqual('lexical_links_pending_semantic_review',report['cross_group_relations'])
        linked=[p for p in report['query_proposals'] if 'distinguishing_relation' in p]
        self.assertEqual(2,len(linked))
        self.assertIn('source side',linked[0]['purpose'])
        self.assertIn('target side',linked[1]['purpose'])
        self.assertNotIn('distinguishing_relation',report['query_proposals'][2])
        self.assertTrue(all(not h['editable'] and h['status']=='unconfirmed' for h in report['hypotheses']))
        unrelated=schedule_hypotheses(files,source_requests=requests)
        self.assertEqual([],unrelated['relation_review']['edges'])

    def test_relation_review_is_bounded_and_keeps_missing_targets(self):
        sources=[{'path':f'api/F{i}.java','blob_id':'a'*40,'symbol':'read','kind':'http_route','line':1,
                  'resolution':'lexical_candidates','targets':[{'path':'shared/Base.java','blob_id':'b'*40,'symbol':'Base','line':1}]}
                 for i in range(40)]
        sources.append({'path':'api/Missing.java','blob_id':'c'*40,'symbol':'Unknown','kind':'java_inheritance',
                        'line':1,'resolution':'unresolved','targets':[]})
        report=comparison_links(sources)
        self.assertEqual(32,len(report['edges']))
        self.assertTrue(report['edges_truncated'])
        self.assertEqual('Unknown',report['unresolved'][0]['symbol'])
        self.assertFalse(report['automatic_selection'])

    def test_http_investigation_reads_discovered_base_without_granting_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'GET /api/widgets/42 returns wrong response',{
                'api/Web.java':'import shared.Guard; @RequestMapping("/api/widgets") class Web extends Guard { '
                    '@GetMapping("/{id}") public int read() { return 0; } }',
                'shared/Guard.java':'package shared; public class Guard { public boolean allowed() { return false; } }',
                'noise/Guard.java':'package noise; class Guard {}',
            })
            index=root/'index';build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            paths={item['path'] for item in report['files']}
            self.assertIn('api/Web.java',paths)
            self.assertIn('shared/Guard.java',paths)
            self.assertNotIn('noise/Guard.java',paths)
            self.assertEqual([],report['allowed_files'])
            self.assertEqual([],report['required_tests'])
            proposals=report['budget']['hypothesis_schedule']['query_proposals']
            selected=next(p for p in proposals if 'distinguishing_relation' in p)
            source=workspace/'inputs/test-run/investigation.json';source.write_text(json.dumps(report))
            prepared=prepare_proposal(workspace,'test-run',source,sha256_file(source),selected['id'])
            self.assertFalse(prepared['automatic_mutation_authorized'])
            self.assertEqual([],prepared['allowed_files'])

    def test_registered_function_family_also_uses_explicit_comparison_not_issue_routes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'SELECT widget_fn(1); returns wrong value',{
                'registry/Register.java':'class Register { void register() { scalar(Widget.class, "widget_fn"); } }',
                'fold/Fold.java':'class Fold {\n@ExecFunction(name = "widget_fn")\npublic static int widget_fn(int n) { return n; }\n}',
                'engine/Widget.cpp':'struct Widget {\nstatic constexpr auto name = "widget_fn";\nint widget_fn(int n) { return n; }\n};',
            })
            index=root/'index';build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            schedule=report['budget']['hypothesis_schedule']
            questions=[p for p in schedule['query_proposals'] if 'distinguishing_relation' in p]
            self.assertGreaterEqual(len(questions),2)
            self.assertTrue(all('widget_fn' in p['purpose'] for p in questions))
            self.assertTrue(any(p['path'].startswith('fold/') for p in questions))
            self.assertTrue(any(p['path'].startswith('engine/') for p in questions))
            self.assertEqual([],report['allowed_files'])
            self.assertEqual([],report['required_tests'])

    def test_navigation_gap_contract_keeps_legacy_v2_and_rejects_invalid_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'decimal_shift(1) is wrong')
            index=root/'index';build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            control=Path(__file__).resolve().parents[1]
            path=root/'report.json'
            legacy=copy.deepcopy(report);legacy['relation_binding'].pop('navigation_gaps')
            path.write_text(json.dumps(legacy))
            validate_document(control,path,'localization-investigation-v2.schema.json')
            for invalid in (-1,True,'0'):
                changed=copy.deepcopy(report);changed['relation_binding']['navigation_gaps']=invalid
                path.write_text(json.dumps(changed))
                with self.assertRaises(QualificationError):
                    validate_document(control,path,'localization-investigation-v2.schema.json')
