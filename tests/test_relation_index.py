import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tests import test_localization_investigation as fixtures
from cirrodata_skills.relation_index import extract_anchors, resolve_anchors, query_relations
from cirrodata_skills.index_binding import validate_index, bind_index, repository_identity, IndexBindingError
from cirrodata_skills.localization_investigation import investigate_run, bound_problem, package_round_robin
from cirrodata_skills.repair_cycle_bootstrap import create_contract
from cirrodata_skills.qualification import QualificationError
from scripts.build_repo_index import build_index
from scripts.validate_artifact_contract import validate_path

ROOT = Path(__file__).resolve().parents[1]


class RelationIndexTest(unittest.TestCase):
    def test_named_literals_link_exact_values_to_declarations_without_case_routes(self):
        text = ('// 中文先导\nclass Settings { static final String KEEP_STATE = "keep_state";\n'
                '// String FAKE = "fake_state";\n}\n')
        records = extract_anchors('Settings.java',text,'a'*40,complete=True)
        values = [r for r in records if r['kind']=='named_literal']
        self.assertEqual(['keep_state'],[r['key'] for r in values])
        self.assertEqual('KEEP_STATE',values[0]['symbol'])
        self.assertEqual(text.index('String KEEP_STATE'),len(text.encode()[:values[0]['byte_offset']].decode()))
        self.assertTrue(all(r['confidence']=='lexical' for r in values))

    def test_large_grammar_anchor_proposes_explicit_fragment_without_budget_expansion(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(Path(directory),
                'ALTER TABLE t MODIFY COLUMN c INT;',
                {'grammar/Sql.g4':'/*'+('x'*70000)+'*/\nstatement : MODIFY COLUMN # modifyColumnClause;\n'})
            index=Path(directory)/'index'
            build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            self.assertEqual([],report['allowed_files'])
            self.assertEqual(65536,report['budget']['max_blob_bytes'])
            actions=report['budget']['deferred_navigation']
            self.assertEqual(1,len(actions))
            self.assertEqual('grammar/Sql.g4',actions[0]['path'])
            self.assertTrue(actions[0]['review_required'])
            self.assertFalse(actions[0]['automatic_execution'] or actions[0]['root_cause_confirmed'])
            self.assertEqual(['modifyColumnClause'],actions[0]['request']['fragments'][0]['terms'])
            self.assertEqual('pass',validate_path(self.write_report(Path(directory),report),ROOT/'schemas')['status'])

    @staticmethod
    def write_report(root,report):
        path=root/'report.json';path.write_text(json.dumps(report));return path

    def test_deferred_navigation_skips_legacy_invalid_and_duplicate_anchors(self):
        from cirrodata_skills.relation_index import deferred_navigation
        hit={'path':'src/a.java','blob_id':'a'*40,'line':1,'symbol':'handler','byte_offset':0}
        actions=deferred_navigation([hit,hit,{**hit,'symbol':'a/b'},{**hit,'byte_offset':-1}],['src/a.java'])
        self.assertEqual(1,len(actions))
        self.assertEqual([],deferred_navigation([{k:v for k,v in hit.items() if k!='byte_offset'}],['src/a.java']))
        self.assertEqual([],deferred_navigation([hit],[]))

    def test_same_symbol_at_distinct_literal_offsets_is_not_collapsed_or_invented(self):
        from cirrodata_skills.relation_index import anchor_navigation
        from cirrodata_skills.investigation_relations import comparison_links
        hit={'path':'src/a.java','blob_id':'a'*40,'line':1,'symbol':'handler','byte_offset':0}
        other={**hit,'line':3,'byte_offset':80}
        requests=anchor_navigation([hit,hit,other],['src/a.java'],inspected=True)
        self.assertEqual([0,80],[q['anchor_byte_offset'] for q in requests])
        self.assertTrue(all(q['reason']=='indexed_anchor_in_inspected_source' for q in requests))
        self.assertTrue(all(not q['automatic_execution'] and not q['root_cause_confirmed'] for q in requests))
        anchors=[{**hit,'line':number+1,'byte_offset':number*10} for number in range(12)]
        self.assertEqual(8,len(anchor_navigation(anchors,['src/a.java'])))
        self.assertEqual([],anchor_navigation([{**hit,'byte_offset':None},{**hit,'line':True}],['src/a.java']))
        # Two declaration sites with the same spelling still remain two links.
        target={**hit,'path':'src/b.java','blob_id':'b'*40}
        relations=[{**anchor,'kind':'function_registration','key':'handler','targets':[target]}
                   for anchor in (hit,other)]
        linked=comparison_links(relations)
        self.assertEqual(2,len(linked['edges']))
        self.assertEqual({0,80},{e['source_byte_offset'] for e in linked['edges']})
        self.assertTrue(all(e['basis']=='explicit_index_navigation_not_semantic_ownership'
                            and not e['root_cause_confirmed'] for e in linked['edges']))

    def test_behavior_yaml_dates_preserved_and_non_json_types_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'input.yaml'
            header = ('schema_version: cirrodata.localization-input/v1\n'
                      'description: date conversion result\n'
                      'source_policy: {historical_patch_available: false, labels_available: false}\n')
            for actual, expected in [('2000-01-01', '2000-01-01'),
                                     ('2000-01-01T12:30:00Z', '2000-01-01T12:30:00+00:00')]:
                p.write_text(header + 'reproduction:\n  operation: convert\n  actual: ' + actual + '\n')
                contract = {'query':'ignored', 'evidence':[{'path':str(p), 'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}]}
                text, _, _ = bound_problem(contract, behavior=True)
                self.assertIn(expected, text)
            p.write_text(header + 'reproduction:\n  actual: !!set {unsupported: null}\n')
            contract['evidence'][0]['sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
            with self.assertRaisesRegex(QualificationError, 'JSON-compatible'):
                bound_problem(contract, behavior=True)

    def test_shared_route_query_retains_ambiguous_handlers_and_ddl_anchor(self):
        with tempfile.TemporaryDirectory() as directory:
            _, repo = fixtures.LocalizationInvestigationTest().fixture(Path(directory),'stream load failure',{
                'http/one.cpp':'server->register_handler(PUT, "/api/{db}/{table}/_stream_load", handler_one);',
                'http/two.cpp':'server->register_handler(PUT, "/api/:db/:table/_stream_load", handler_two);',
                'http/case.cpp':'server->register_handler(PUT, "/api/ADMIN/Reset", admin_handler);',
                'grammar/Sql.g4':'statement : CREATE TABLE # createTable;',
                'fe/Builder.java':'public void visitCreateTable(Context c) {}'})
            index = Path(directory)/'index'
            build_index(repo,index,65536,False,[],True)
            binding = validate_index(repo,index)
            hits,_ = query_relations(repo,index,binding['head_sha'],['/api/demo/t/_stream_load','createtable'])
            routes = [h for h in hits if h['kind']=='http_route']
            self.assertEqual(2,len(routes))
            self.assertTrue(all(h['match_basis']=='literal_route_template' for h in routes))
            self.assertTrue(all(h['semantic_resolution']=='not_evaluated' for h in hits))
            self.assertIn('grammar_label',{h['kind'] for h in hits})
            self.assertNotIn('src/Noise.cpp',{h['path'] for h in hits})
            lower,_ = query_relations(repo,index,binding['head_sha'],['/api/admin/reset'])
            self.assertEqual([],lower)
            exact,_ = query_relations(repo,index,binding['head_sha'],['/api/ADMIN/Reset'])
            self.assertEqual(['http/case.cpp'],[h['path'] for h in exact])

    def test_literal_navigation_does_not_guess_source_paths_or_route_suffixes(self):
        from cirrodata_skills.relation_index import navigation_keys, route_matches
        keys = navigation_keys('CREATE TABLE t(a INT); PUT http://localhost:8040/api/db/t/_stream_load?label=x')
        self.assertIn('createtable', keys)
        self.assertIn('/api/db/t/_stream_load', keys)
        self.assertTrue(route_matches('/api/{db}/{table}/_stream_load','/api/db/t/_stream_load'))
        self.assertTrue(route_matches('/api/:db/:table/_stream_load','/api/db/t/_stream_load'))
        self.assertFalse(route_matches('/api/{db}/{table}/_stream_load','/other/db/t/_stream_load'))
        self.assertFalse(route_matches('/api/{db}/{table}/_stream_load','/api/db/t/_stream_load/extra'))
        self.assertEqual([],navigation_keys('load fails and needs investigation'))

    def test_hypotheses_keep_competing_evidence_without_inventing_alternatives(self):
        from cirrodata_skills.investigation_hypotheses import schedule_hypotheses
        def clue(path, kind='source', symbols=None):
            return {'path':path, 'kind':kind, 'blob_id':'a'*40,
                    'symbol_evidence':symbols if symbols is not None else [{'term':'widget','kind':'code_reference','line':1}]}
        report = schedule_hypotheses([clue('fe/a/A.java'), clue('be/b/b.cpp'),
                                     clue('tests/check.sql','test'), clue('be/noise.cpp',symbols=[])])
        self.assertEqual(2, len(report['hypotheses']))
        self.assertTrue(all(h['status']=='unconfirmed' and not h['editable'] for h in report['hypotheses']))
        self.assertFalse(report['automatic_selection'])
        truncated = schedule_hypotheses([clue('fe/a/A.java'), clue('be/b/b.cpp')], limit=1)
        self.assertEqual(1,len(truncated['deferred_hypothesis_ids']))
        self.assertEqual(1,len(schedule_hypotheses([clue('fe/a/A.java')])['hypotheses']))
        self.assertEqual([],schedule_hypotheses([])['hypotheses'])
        original = schedule_hypotheses([clue('fe/a/A.java')])['hypotheses'][0]
        changed = clue('fe/a/A.java'); changed['blob_id'] = 'b'*40
        revised = schedule_hypotheses([changed])['hypotheses'][0]
        self.assertEqual(original['id'],revised['id'])
        self.assertNotEqual(original['evidence_sha256'],revised['evidence_sha256'])
        for invalid in (0,9,-1,True):
            with self.assertRaises(ValueError):
                schedule_hypotheses([],limit=invalid)

    def test_package_budget_does_not_let_one_directory_hide_other_layers(self):
        crowded = [f'fe/large/F{i}.java' for i in range(70)]
        paths = crowded + ['fe/small/Owner.java', 'be/scalar/owner.cpp', 'test/scalar/check.sql']
        ordered = package_round_robin(paths)
        self.assertEqual([crowded[0], *paths[70:]], ordered[:4])
        self.assertEqual(crowded, [p for p in ordered if p.startswith('fe/large/')])
        self.assertEqual(set(paths), set(ordered))
        self.assertEqual(len(paths), len(ordered))
        self.assertEqual([], package_round_robin([]))
        self.assertEqual(['a.cpp', 'other/b.cpp', 'c.cpp'], package_round_robin(['a.cpp', 'c.cpp', 'other/b.cpp']))

    def test_anchor_families_keep_missing_visitors_and_ambiguous_targets(self):
        examples = {
            'Register.java': 'scalar(Widget.class, "widget_fn");\n@ExecFunction(name = "widget_fn")',
            'be/new/function.cpp': 'static constexpr auto name = "widget_fn";',
            'be/other/function.h': 'static constexpr auto name = "widget_fn";',
            'Doris.g4': 'statement : CREATE # createTable | ALTER # modifyColumnClause;',
            'Builder.java': 'public void visitCreateTable(Context ctx) {}',
            'http.cpp': 'server->register_handler(HttpMethod::PUT, "/api/_stream_load", handler);',
            'Vars.java': 'public static final String FLAG = "debug_flag";\n@VarAttr(name = FLAG) boolean flag;',
            'types.thrift': 'struct Request { 1: i32 id; }',
            'noise.java': '// scalar(Fake.class, "not_real");',
        }
        anchors = [r for path, text in examples.items() for r in extract_anchors(path,text,'a'*40,complete=True)]
        edges = resolve_anchors(anchors)
        registration = next(r for r in edges if r['kind'] == 'function_registration')
        self.assertEqual(3, len(registration['targets']))
        self.assertEqual('unresolved', next(r for r in edges if r['key']=='modifycolumnclause')['resolution'])
        self.assertEqual('lexical_candidates', next(r for r in edges if r['kind']=='grammar_label' and r['key']=='createtable')['resolution'])
        self.assertTrue({'http_route','session_variable','protocol_declaration'} <= {r['kind'] for r in edges})
        self.assertNotIn('not_real',{r['key'] for r in edges})

    def test_shared_index_consumed_by_behavior_v2_and_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo = fixtures.LocalizationInvestigationTest().fixture(Path(directory), 'widget_fn behavior', {
                'src/Registry.java':'scalar(Widget.class, "widget_fn");',
                'be/function.cpp':'struct Widget { static constexpr auto name = "widget_fn"; };',
            })
            index = Path(directory)/'index'
            build_index(repo,index,1024,False,[],True)
            binding = validate_index(repo,index)
            self.assertEqual('cirrodata.repository-index-binding/v2',binding['schema_version'])
            evidence = workspace/'inputs/behavior-run/input.json'
            evidence.parent.mkdir(parents=True)
            payload = {'schema_version':'cirrodata.localization-input/v1','case_id':'fixture','description':'function response differs',
                       'reproduction':{'operation':'invoke widget_fn', 'actual':'widget_fn returns zero','expected':'one'},
                       'source_policy':{'historical_patch_available':False,'labels_available':False}}
            evidence.write_text(json.dumps(payload))
            create_contract(workspace_value=str(workspace),run_id='behavior-run',repo_value=str(repo),
                            base_ref='HEAD',query='function response differs',evidence_values=[str(evidence)],control_root_value=str(ROOT))
            with self.assertRaises(QualificationError):
                investigate_run(workspace,'behavior-run')
            report = investigate_run(workspace,'behavior-run',relation_index=index)
            self.assertEqual('cirrodata.localization-investigation/v2',report['schema_version'])
            self.assertTrue(report['relation_evidence'])
            sampling = report['budget']['candidate_sampling']
            self.assertEqual('parent_directory_round_robin/v1', sampling['strategy'])
            self.assertEqual(2, sampling['candidate_groups'])
            self.assertEqual([], sampling['deferred_paths'])
            self.assertEqual([],report['allowed_files'])
            output=Path(directory)/'report.json'; output.write_text(json.dumps(report))
            self.assertEqual('pass',validate_path(output,ROOT/'schemas')['status'])
            with (index/'relations.jsonl').open('a') as handle: handle.write('{}\n')
            with self.assertRaises(IndexBindingError):
                query_relations(repo,index,binding['head_sha'],['widget_fn'])

    def test_v1_index_remains_readable_but_cannot_satisfy_relation_query(self):
        with tempfile.TemporaryDirectory() as directory:
            _, repo = fixtures.LocalizationInvestigationTest().fixture(Path(directory), 'decimal_shift')
            index=Path(directory)/'index'
            build_index(repo,index,1024,False,[],True)
            summary=json.loads((index/'summary.json').read_text())
            summary['repository_binding']=bind_index(repo,index,repository_identity(repo),config={},producer='legacy-fixture')
            (index/'summary.json').write_text(json.dumps(summary))
            legacy=validate_index(repo,index)
            self.assertEqual('cirrodata.repository-index-binding/v1',legacy['schema_version'])
            with self.assertRaises(IndexBindingError):
                query_relations(repo,index,legacy['head_sha'],['decimal_shift'])

    def test_behavior_projection_excludes_version_and_label_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'input.json'
            data={'schema_version':'cirrodata.localization-input/v1','description':'loader fails',
                  'reproduction':{'operation':'restart loader','actual':'E_100','expected':'resume',
                                  'version':'PoisonVersion()', 'root_cause':'PoisonOwner()'},
                  'source_policy':{'historical_patch_available':False,'labels_available':False}}
            p.write_text(json.dumps(data)); raw=p.read_bytes()
            text,sql,_=bound_problem({'query':'ignored','evidence':[{'path':str(p),'sha256':hashlib.sha256(raw).hexdigest()}]},behavior=True)
            self.assertIsNone(sql)
            self.assertIn('restart loader',text)
            self.assertNotIn('Poison',text)
