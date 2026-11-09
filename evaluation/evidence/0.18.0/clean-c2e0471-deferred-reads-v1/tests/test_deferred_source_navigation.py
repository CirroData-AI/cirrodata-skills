import json
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.deferred_source_navigation import deferred_type_requests
from cirrodata_skills.fragment_requests import LINE_VERSION
from cirrodata_skills.investigation_hypotheses import schedule_hypotheses
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from tests import test_business_navigation as business_tests


class DeferredSourceNavigationTest(unittest.TestCase):
    def test_bare_groovy_helper_does_not_jump_to_same_named_java_method(self):
        helper = {'path': 'tests/case.groovy', 'blob_id': 'c' * 40,
            'candidates': [{'helper': 'makeFixture', 'line': 10, 'query_sha256': 'd' * 64}]}
        rows, stats = deferred_type_requests([], lambda path: self.fail('unbound cross-language lookup'),
            helper_entries=[helper], declarations={'makeFixture': [{'path': 'test/Unrelated.java', 'line': 7}]})
        self.assertEqual([], rows)
        self.assertEqual(0, stats['metadata_tree_lookups'])
        self.assertEqual('helper_receiver_or_language_binding_unresolved', stats['gaps'][0]['status'])
        self.assertEqual(1, stats['gaps'][0]['excluded_cross_language_declarations'])

    def test_literal_helper_queries_keep_query_hash_and_ambiguous_definitions_unknown(self):
        helper = {'path': 'tests/case.groovy', 'blob_id': 'c' * 40,
            'candidates': [{'helper': 'compareResults', 'line': 10, 'query_sha256': 'd' * 64}]}
        declarations = {'compareResults': [{'path': f'framework/Helper{i}.groovy', 'line': 4} for i in range(5)]}
        rows, stats = deferred_type_requests([], lambda path: 'b' * 40,
            helper_entries=[helper], declarations=declarations)
        self.assertEqual(4, len(rows))
        self.assertEqual('helper_declaration_candidates_truncated', stats['gaps'][0]['status'])
        for row in rows:
            link = row['written_dependency']
            self.assertEqual(['d' * 64], link['query_sha256'])
            self.assertFalse(link['necessary_companion'])
            self.assertIn('not_receiver_or_overload_resolution', link['binding'])

    def entry(self, source, target):
        return {'path': source, 'blob_id': 'a' * 40, 'methods': [{'symbol': 'helper', 'local_depth': 1}],
            'deferred_type_candidates': [{'path': target, 'symbol': 'ResolvedFields', 'target_line': 3,
                'source_method': 'helper', 'source_line': 8, 'expected_qualified_name': 'rules.ResolvedFields'}]}

    def test_only_written_local_bodies_seed_exact_metadata_requests(self):
        looked = []
        def tree(path):
            looked.append(path); return 'b' * 40
        entries = [self.entry('api/Entry.java', 'rules/ResolvedFields.java')]
        rows, stats = deferred_type_requests(entries, tree)
        self.assertEqual(['rules/ResolvedFields.java'], looked)
        self.assertEqual(LINE_VERSION, rows[0]['request']['schema_version'])
        self.assertEqual(0, stats['body_bytes_read'])
        entries[0]['methods'][0]['local_depth'] = 0
        rows, _ = deferred_type_requests(entries, tree)
        self.assertEqual([], rows)

    def test_lookup_budget_missing_file_and_round_robin_are_explicit(self):
        entries = [self.entry(f'src/{i}.java', f'rules/{i}.java') for i in range(12)]
        rows, stats = deferred_type_requests(entries, lambda path: None if path.endswith('0.java') else 'b' * 40)
        self.assertEqual(8, stats['metadata_tree_lookups'])
        self.assertTrue(stats['candidates_truncated'])
        self.assertEqual(7, len(rows))
        self.assertEqual('exact_tree_file_unavailable', stats['gaps'][0]['status'])

    def test_three_written_targets_survive_the_eight_question_cap(self):
        entries = [self.entry('api/Entry.java', f'rules/Choice{i}.java') for i in range(3)]
        rows, _ = deferred_type_requests(entries, lambda path: 'b' * 40)
        for row in rows:
            row['written_dependency']['target_symbol'] = Path(row['path']).stem
        ordinary = [{'path': f'src/{i}/Other.java', 'blob_id': 'a' * 40, 'kind': 'source',
            'symbol_evidence': [{'kind': 'function_definition', 'term': 'run', 'line': 1}]} for i in range(8)]
        requests = [{'path': f'src/{i}/Other.java', 'blob_id': 'a' * 40,
            'request': {'fragments': [{'path': f'src/{i}/Other.java', 'offset': 0, 'length': 100, 'terms': ['run']}]}}
            for i in range(8)]
        result = schedule_hypotheses(ordinary, source_requests=requests, written_dependencies=rows)
        self.assertEqual(8, len(result['query_proposals']))
        self.assertEqual(3, sum(q.get('question_kind') == 'inspect_written_dependency_target' for q in result['query_proposals']))
        self.assertTrue(result['question_candidates_truncated'])

    def test_generated_exact_line_question_can_enter_existing_controlled_cycle(self):
        with tempfile.TemporaryDirectory() as directory:
            sources = {'api/ShowNebulasCommand.java': '''package api;
import rules.NoiseA;
import rules.NoiseB;
import rules.NoiseC;
import rules.NoiseD;
import rules.ResolvedFields;
class Factory { ShowNebulasCommand create() { return new ShowNebulasCommand(); } }
class ShowNebulasCommand {
 public ShowNebulasCommand() { build(); }
 private void build() { new NoiseA(); new NoiseB(); new NoiseC(); new NoiseD(); new ResolvedFields(); }
}'''}
            sources.update({f'rules/{name}.java': f'package rules;\nclass {name} {{}}\n'
                            for name in ('NoiseA', 'NoiseB', 'NoiseC', 'NoiseD', 'ResolvedFields')})
            report = business_tests.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong', 'SHOW NEBULAS;', sources)
            questions = report['budget']['hypothesis_schedule']['query_proposals']
            selected = next(q for q in questions if q['path'] == 'rules/ResolvedFields.java')
            self.assertEqual(LINE_VERSION, selected['fragment_request']['schema_version'])
            workspace = Path(directory) / 'workspace'
            self.assertTrue((workspace / 'runs/business').is_dir())
            source = workspace / 'inputs/business/source.json'
            source.write_text(json.dumps(report))
            prepared = prepare_proposal(workspace, 'business', source, sha256_file(source), selected['id'])
            plan = append_action(workspace, 'business', Path(prepared['action_request']))
            read = inspect_next(workspace, 'business', Path(prepared['fragment_request']))
            self.assertIn('ResolvedFields', read['report']['fragments'][0]['text'])
            assessment = source.parent / 'assessment.json'
            assessment.write_text(json.dumps({'outcome': 'inconclusive', 'observation': 'Declaration only, responsibility unknown.',
                'fragment_report_sha256': read['sha256']}))
            result = append_action(workspace, 'business', assessment, parent_sha256=plan['sha256'])
            self.assertEqual('assessed_unreviewed', result['report']['state'])
            self.assertEqual([], result['report']['allowed_files'])
