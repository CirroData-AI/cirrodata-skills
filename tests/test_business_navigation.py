import json
from pathlib import Path
import tempfile
import unittest

import yaml

from tests import test_localization_investigation as fixtures
from scripts.build_repo_index import build_index
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.repair_cycle_bootstrap import create_contract
from cirrodata_skills.semantic_retrieval import session_switch_focus
from cirrodata_skills.sql_problem_features import project_problem

ROOT = Path(__file__).resolve().parents[1]
POLICY = yaml.safe_load((ROOT / 'knowledge-map/investigation-semantics.yaml').read_text())


class BusinessNavigationTest(unittest.TestCase):
    def test_bound_session_switch_focus_gets_inspected_before_unfocused_cast(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'Buffered merge yields different rows',
                'SELECT CAST(x AS INT) FROM t; SET enable_buffered_merge = false; SELECT x FROM t;',
                {'engine/buffered_merge.cpp': 'bool buffered_merge() { return enable_buffered_merge_cache; }',
                 'engine/Other.cpp': 'bool other() { return enable_buffered_merge; }',
                 'engine/Cast.java': 'class Cast {\n public Object castToInt() { return null; }\n}'})
        path = 'engine/buffered_merge.cpp'
        self.assertEqual(path, report['budget']['candidate_sampling']['scheduled_paths'][0])
        source = report['files'][0]
        self.assertEqual(path, source['path'])
        self.assertEqual('inspected_lexically', source['inspection_status'])
        self.assertEqual('related_switch_spelling_and_description_filename', source['operation_evidence']['confidence'])
        self.assertIn('buffered_merge', {clue['term'] for clue in source['symbol_evidence']})
        self.assertLessEqual(report['budget']['total_search_probes'], 12)
        self.assertEqual([], report['allowed_files'])
        self.assertFalse(report['automatic_mutation_authorized'])

    def test_session_switch_focus_ignores_background_or_ambiguous_assignments(self):
        description = 'Buffered merge and sorted output yield different rows'
        for sql in ('-- SET enable_buffered_merge = false;\nSELECT x FROM t;',
                    "SELECT 'SET enable_buffered_merge = false';",
                    'SET enable_buffered_merge = false OR 1;',
                    'SET enable_unrelated_feature = false;',
                    'SET enable_buffered_merge = false; SET enable_sorted_output = false;'):
            with self.subTest(sql=sql):
                self.assertIsNone(session_switch_focus(sql, description))

    def test_auxiliary_operation_companions_keep_the_source_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'Wrong function result',
                'SELECT custom_value(CAST(x AS INT));', {
                    'native/custom.cpp': 'int custom_value(int x) { return x; }',
                    'values/IntLiteral.java': '''class IntLiteral {
 public Object castToInt() { ctx.getDateLiteral(); return null; }
}''',
                    'values/Context.java': 'class Context {\n public DateLiteral getDateLiteral() { return null; }\n}',
                    'values/DateLiteral.java': 'class DateLiteral {}',
                })
            row = next(r for r in report['files'] if r['path'] == 'values/DateLiteral.java')
            self.assertEqual(1, row['operation_evidence']['retrieval_priority'])

    def test_argument_cast_business_candidates_do_not_preempt_direct_function(self):
        with tempfile.TemporaryDirectory() as directory:
            sources = {
                'values/IntLiteral.java': 'package values; class IntLiteral extends BaseLiteral {}',
                'values/BaseLiteral.java': 'package values; class BaseLiteral { public Object uncheckedCastTo(Object type) { return type; } }',
                'engine/function_remainder.cpp': 'int custom_remainder(int x) { return x; }',
            }
            sources.update({f'values/CastLiteral{i}.java': f'class CastLiteral{i} {{\n public Object castToInt() {{ return null; }}\n}}' for i in range(15)})
            report = self.report(directory, 'Wrong boundary result',
                'SELECT custom_remainder(CAST(x AS INT), -1);', sources)
            self.assertEqual('engine/function_remainder.cpp', report['files'][0]['path'])
            self.assertEqual(1, report['problem_features']['operations'][0]['retrieval_priority'])
            self.assertEqual([], report['allowed_files'])

    def test_load_domain_word_is_not_a_protocol_qualifier(self):
        from cirrodata_skills.business_navigation import BusinessSymbols
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, repo = fixtures.LocalizationInvestigationTest().fixture(root, 'LOCAL INFILE disconnects', {
                'stats/LoadStatistic.java': 'class LoadStatistic {\n public void executeLoad() {}\n}',
                'ingest/LocalLoad.java': 'class LocalLoad {\n public void executeLoad() {}\n}',
                'wire/Dispatcher.java': 'class Dispatcher {\n public void executeMysqlLoad() {}\n}',
            })
            index = root / 'index'
            build_index(repo, index, 512, False, [], True)
            import subprocess
            baseline = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip()
            features = project_problem('LOAD DATA LOCAL INFILE', POLICY, [])
            business = BusinessSymbols(repo, index, baseline, features)
            self.assertNotIn('stats/LoadStatistic.java', business.candidates)
            self.assertIn('ingest/LocalLoad.java', business.candidates)
            self.assertIn('wire/Dispatcher.java', business.candidates)

    def report(self, directory, description, sql, sources):
        root = Path(directory)
        workspace, repo = fixtures.LocalizationInvestigationTest().fixture(root, description, sources)
        path = workspace / 'inputs/business/input.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({'schema_version': 'cirrodata.localization-input/v1', 'case_id': 'business',
            'description': description, 'reproduction': {'sql': sql},
            'source_policy': {'labels_available': False, 'historical_patch_available': False}}))
        create_contract(workspace_value=str(workspace), run_id='business', repo_value=str(repo), base_ref='HEAD',
            query=description, evidence_values=[str(path)], control_root_value=str(ROOT))
        index = root / 'index'
        build_index(repo, index, 512, False, [], True)
        return investigate_run(workspace, 'business', relation_index=index)

    def test_modify_column_discovers_business_method_not_only_parser(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'ALTER TABLE MODIFY COLUMN accepts a forbidden change',
                'ALTER TABLE t MODIFY COLUMN k VARCHAR(40);', {
                    'syntax/Visitor.java': 'class Visitor {\n public void visitModifyColumn() {}\n}',
                    'engine/SchemaEvolution.java': 'class SchemaEvolution {\n public void processModifyColumn() {}\n}',
                    'noise/Fake.java': '// void processModifyColumn() {}\nclass Fake {}',
                })
            paths = [r['path'] for r in report['files']]
            self.assertIn('engine/SchemaEvolution.java', paths)
            self.assertNotIn('noise/Fake.java', paths)
            self.assertLess(paths.index('engine/SchemaEvolution.java'), paths.index('syntax/Visitor.java'))
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])

    def test_literal_method_inheritance_retains_parent_and_child_not_other_package(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'Literal conversion differs from column execution',
                'SELECT CAST(CAST(0.0001 AS DOUBLE) AS BOOLEAN);', {
                    'values/DoubleLiteral.java': 'package values; class DoubleLiteral extends FractionalLiteral {\n public Object uncheckedCastTo(Object type) { return super.uncheckedCastTo(type); }\n}',
                    'values/FractionalLiteral.java': 'package values; class FractionalLiteral { public Object uncheckedCastTo(Object type) { return type; } }',
                    'unrelated/FractionalLiteral.java': 'package other; class FractionalLiteral {}',
                })
            paths = {r['path'] for r in report['files']}
            self.assertIn('values/DoubleLiteral.java', paths)
            self.assertIn('values/FractionalLiteral.java', paths)
            self.assertNotIn('unrelated/FractionalLiteral.java', paths)
            inheritance = [r for r in report['relation_evidence'] if r['kind'] == 'java_inheritance']
            self.assertTrue(inheritance)
            self.assertTrue(all(r['semantic_resolution'] == 'not_evaluated' for r in inheritance))

    def test_getter_return_companion_is_bounded_and_not_runtime_type_proof(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'LOAD DATA LOCAL INFILE disconnects',
                "LOAD DATA LOCAL INFILE '/tmp/input' INTO TABLE t;", {
                    'ingest/LocalLoad.java': 'class LocalLoad {\n public void executeLoad() { ctx.getWireChannel().fetchOnePacket(); }\n}',
                    'ctx/Context.java': 'class Context {\n public MysqlWire getWireChannel() { return wire; }\n}',
                    'net/MysqlWire.java': 'class MysqlWire {\n Object fetchOnePacket() { return null; }\n}',
                    'noise/Comment.java': '// Object getWireChannel() { return null; }\nclass Comment {}',
                })
            self.assertIn('net/MysqlWire.java', [r['path'] for r in report['files']])
            records = report['budget']['business_navigation']['getter_companions']
            self.assertTrue(records)
            self.assertTrue(all(r['receiver_and_override_resolution'] == 'not_evaluated' for r in records))
            self.assertFalse(report['budget']['business_navigation']['getter_companions_are_necessary_files'])
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)

    def test_sql_operation_gates_ignore_comments_strings_and_separate_statements(self):
        def operations(sql):
            return {r['id'] for r in project_problem(sql, POLICY, [], sql_text=sql)['operations']}
        self.assertIn('transaction_rollback', operations('BEGIN; INSERT INTO t VALUES(1); ROLLBACK;'))
        self.assertIn('privilege_change', operations('REVOKE SELECT_PRIV ON d.t FROM u;'))
        self.assertIn('distribution_definition', operations('CREATE TABLE t(k INT) DISTRIBUTED BY HASH(k);'))
        self.assertNotIn('column_modification', operations('ALTER TABLE t ADD COLUMN x INT; SELECT modify(column);'))
        self.assertNotIn('local_file_load', operations("SELECT 'LOAD DATA LOCAL INFILE' -- LOAD DATA LOCAL INFILE\n;"))

    def test_inherited_conversion_without_child_override_has_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            sources = {
                'values/DoubleLiteral.java': 'package values; class DoubleLiteral extends FractionalLiteral {}',
                'values/FractionalLiteral.java': 'package values; class FractionalLiteral {\n public Object uncheckedCastTo(Object type) { return type; }\n}',
            }
            sources.update({f'syntax/Parser{i}.java': f'class Parser{i} {{\n public Object visitCast() {{ return null; }}\n}}' for i in range(15)})
            report = self.report(directory, 'DOUBLE literal cast disagrees with row execution',
                'SELECT CAST(CAST(1 AS DOUBLE) AS BOOLEAN);', sources)
            paths = [r['path'] for r in report['files']]
            self.assertIn('values/DoubleLiteral.java', paths[:5])
            self.assertIn('values/FractionalLiteral.java', paths[:5])
            self.assertTrue(all(not r['editable'] for r in report['files']))

    def test_accessor_pair_is_comparison_candidate_not_proven_protocol_flow(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'LOAD DATA LOCAL INFILE rejects a column description',
                "LOAD DATA LOCAL INFILE '/tmp/input' INTO TABLE t;", {
                    'ingest/LocalLoad.java': 'class LocalLoad {\n public void executeLoad() { getColumns(desc); }\n public String getColumns(Object desc) { return text; }\n}',
                    'task/RemoteLoad.java': 'class RemoteLoad {\n public void setColumnExpression(String value) { parse(value); }\n}',
                    'noise/Display.java': 'class Display {\n public void setColumnExpression(String value) {}\n}',
                })
            self.assertIn('task/RemoteLoad.java', [r['path'] for r in report['files']])
            records = report['budget']['business_navigation']['accessor_pair_companions']
            self.assertTrue(records)
            self.assertTrue(all(not r['data_flow_verified'] for r in records))
            self.assertNotIn('noise/Display.java', [r['path'] for r in records])

    def test_string_only_declaration_does_not_become_business_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'MODIFY COLUMN accepts a forbidden change',
                'ALTER TABLE t MODIFY COLUMN k INT;', {
                    'schema/Fake.java': 'class Fake { String text = "public void processModifyColumn() {}"; }',
                    'schema/Actual.java': 'class Actual {\n public void processModifyColumn() {}\n}',
                })
            self.assertIn('schema/Actual.java', [r['path'] for r in report['files']])
            self.assertNotIn('schema/Fake.java', [r['path'] for r in report['files']])

    def test_large_business_body_remains_deferred_with_same_source_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.report(directory, 'ALTER TABLE MODIFY COLUMN needs validation',
                'ALTER TABLE t MODIFY COLUMN k INT;', {
                    'schema/Evolution.java': 'class Evolution {\n public void processModifyColumn() {}\n' + (' ' * 70000) + '}',
                })
            row = next(r for r in report['files'] if r['path'] == 'schema/Evolution.java')
            self.assertEqual('deferred_budget', row['inspection_status'])
            self.assertEqual([], row['implementation_evidence'])
            self.assertEqual(65536, report['budget']['max_blob_bytes'])
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)

    def test_companion_ambiguity_is_retained_but_truncated_at_four(self):
        with tempfile.TemporaryDirectory() as directory:
            sources = {
                'ingest/LocalLoad.java': 'class LocalLoad {\n public void executeLoad() { ctx.getWireChannel(); }\n}',
                'ctx/Context.java': 'class Context {\n public MysqlWire getWireChannel() { return wire; }\n}',
            }
            sources.update({f'wire{i}/MysqlWire.java': f'package wire{i}; class MysqlWire {{}}' for i in range(6)})
            report = self.report(directory, 'LOAD DATA LOCAL INFILE disconnects',
                "LOAD DATA LOCAL INFILE '/tmp/input' INTO TABLE t;", sources)
            budget = report['budget']['business_navigation']
            self.assertTrue(budget['getter_companions_truncated'])
            self.assertEqual(4, len(budget['getter_companions']))
            self.assertTrue(all(r['receiver_and_override_resolution'] == 'not_evaluated' for r in budget['getter_companions']))
