import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from cirrodata_skills.fragment_requests import MATCH_VERSION, match_offset, validate_request
from cirrodata_skills.groovy_body_navigation import declaration_facts
from cirrodata_skills.helper_continuations import declaration_catalog, filename_targets
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.investigation_session import inspect_next, fragment_status
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from tests import test_business_navigation as fixtures
from tests import test_test_fragment_navigation as fragments


class DeclarationNavigationTest(unittest.TestCase):
    def item(self, path='framework/Probe.groovy', name='probe', occurrence=1, length=8192):
        return {'path': path, 'blob_id': 'a' * 40, 'match_term': name, 'occurrence': occurrence,
                'match_kind': 'groovy_declaration', 'length': length, 'terms': [name]}

    def test_declaration_mode_skips_calls_strings_comments_and_preserves_overload_count(self):
        raw = ('probe(1)\n// void probe() {}\nString note = "void probe() {}"\n'
               + '// pad\n' * 1600 + 'static <T> String\n probe(T x) { return "ok" }\n'
               + 'void probe(int x, int y) {}\n').encode()
        diagnostics = {}
        offset = match_offset(raw, self.item(), diagnostics=diagnostics)
        self.assertGreater(offset, 8192)
        self.assertTrue(raw[offset:].startswith(b'static <T> String'))
        self.assertEqual(2, diagnostics['candidate_count'])
        self.assertEqual(diagnostics['header_line'] + 1, diagnostics['symbol_line'])
        text = raw[offset:offset + 8192].decode()
        self.assertEqual('exact_read_declaration_body', declaration_facts(text, 'probe', 2)['status'])
        self.assertEqual('not_verified', diagnostics['overload_resolution'])
        legacy = self.item(); legacy.pop('match_kind')
        self.assertEqual(0, match_offset(raw, legacy))
        with self.assertRaises(QualificationError):
            match_offset(raw, self.item(occurrence=3))

    def test_fully_qualified_call_keeps_all_filename_candidates_and_dynamic_receiver_unknown(self):
        value = declaration_facts('void run(String q) {\n acme.tools.Proof.compare(q, q)\n}', 'run', 1)
        self.assertIn('acme.tools.Proof.compare', [c['written_name'] for c in value['calls']])
        catalog = declaration_catalog({}, [], indexed_files=['one/Proof.groovy', 'two/Proof.groovy'])
        targets = filename_targets(catalog, 'acme.tools.Proof')
        self.assertEqual(2, len(targets))
        self.assertTrue(all(r['filename_candidate_count'] == 2 for r in targets))
        self.assertTrue(all(r['written_qualifier'] == 'acme.tools.Proof' for r in targets))
        for name in ('this.Proof', 'super.Proof', 'receiver.execute', 'factory().Proof'):
            self.assertEqual([], filename_targets(catalog, name))
        self.assertEqual('not_verified', value['branch_execution'])

    def test_declaration_requests_fail_closed_on_kind_language_and_boolean_occurrence(self):
        value = {'schema_version': MATCH_VERSION, 'fragments': [self.item()]}
        validate_request(value)
        for field, bad in [('match_kind', 'unknown'), ('path', 'x.cpp'), ('occurrence', True)]:
            changed = copy.deepcopy(value); changed['fragments'][0][field] = bad
            with self.assertRaises(QualificationError):
                validate_request(changed)
        changed = copy.deepcopy(value)
        changed['fragments'][0]['parameter_hints'] = [{'index': True, 'written_type': 'String'}]
        with self.assertRaises(QualificationError):
            validate_request(changed)

    def test_written_parameter_hints_select_candidate_but_do_not_resolve_overloads(self):
        raw = ('static Object pick(Object conn, PreparedStatement stmt) { return stmt }\n'
               'static Object pick(Object conn, String sql) { return sql }\n').encode()
        item = self.item(name='pick'); item['parameter_hints'] = [{'index': 1, 'written_type': 'String'}]
        diagnostics = {}
        offset = match_offset(raw, item, diagnostics=diagnostics)
        self.assertIn(b'String sql', raw[offset:offset + 100])
        self.assertEqual(2, diagnostics['declaration_count'])
        self.assertEqual(1, diagnostics['candidate_count'])
        self.assertEqual('not_verified', diagnostics['overload_resolution'])
        item['parameter_hints'][0]['written_type'] = 'java.lang.String'
        diagnostics = {}
        match_offset(raw, item, diagnostics=diagnostics)
        self.assertEqual(2, diagnostics['candidate_count'])
        self.assertEqual('no_exact_written_match_all_candidates_retained', diagnostics['parameter_hint_result'])
        self.assertEqual('not_verified', diagnostics['overload_resolution'])

    def _report(self, directory, text):
        return fixtures.BusinessNavigationTest().report(directory, 'Wrong result', 'select mystery(1)', {
            'src/value.cpp': 'int mystery(int x) { return x; }',
            'framework/Probe.groovy': text})

    def test_full_blob_charge_cache_repeat_and_locator_parser_drift_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            text = 'probe(1)\n' + '// pad\n' * 12000 + 'static <T> String probe(T x) { return "ok" }\n'
            self._report(directory, text)
            root = Path(directory); workspace = root / 'workspace'
            # The fixture's exact source directory is held in the run contract.
            contract = json.loads((workspace / 'runs/business/repair-cycle-input.json').read_text())
            repo = Path(contract['repository']['path'])
            item = self.item(); item['blob_id'] = subprocess.check_output(
                ['git', '-C', str(repo), 'rev-parse', 'HEAD:framework/Probe.groovy'], text=True).strip()
            path = workspace / 'inputs/business/decl.json'
            path.write_text(json.dumps({'schema_version': MATCH_VERSION, 'fragments': [item]}))
            first = inspect_next(workspace, 'business', path)
            self.assertEqual(len(text.encode()), first['report']['round_read_bytes'])
            self.assertEqual('groovy_declaration', first['report']['fragments'][0]['locator']['kind'])
            repeated = inspect_next(workspace, 'business', path, parent_sha256=first['sha256'])
            self.assertEqual(0, repeated['report']['round_read_bytes'])
            self.assertEqual(len(text.encode()), repeated['report']['cache_read_bytes'])
            self.assertTrue(repeated['report']['fragments'][0]['reused'])
            read = Path.read_bytes
            def drift(p):
                raw = read(p)
                return raw + b'\n# locator drift\n' if p.name == 'groovy_body_navigation.py' else raw
            with mock.patch.object(Path, 'read_bytes', drift), self.assertRaisesRegex(QualificationError, 'history binding drift'):
                fragment_status(workspace, 'business')

    def test_absent_declaration_still_charges_failed_source_read(self):
        with tempfile.TemporaryDirectory() as directory:
            text = 'probe(1)\n' + '// pad\n' * 12000
            self._report(directory, text)
            workspace = Path(directory) / 'workspace'
            contract = json.loads((workspace / 'runs/business/repair-cycle-input.json').read_text())
            repo = Path(contract['repository']['path'])
            item = self.item(); item['blob_id'] = subprocess.check_output(
                ['git', '-C', str(repo), 'rev-parse', 'HEAD:framework/Probe.groovy'], text=True).strip()
            path = workspace / 'inputs/business/missing.json'; path.write_text(json.dumps({'schema_version': MATCH_VERSION, 'fragments': [item]}))
            with self.assertRaisesRegex(QualificationError, 'occurrence absent'):
                inspect_next(workspace, 'business', path)
            status = fragment_status(workspace, 'business')
            self.assertEqual(len(text.encode()), status['charged_read_bytes'])
            self.assertEqual(0, status['completed_rounds'])

    def test_conditional_sql_forwarding_reads_callee_and_offers_same_file_continuation(self):
        with tempfile.TemporaryDirectory() as directory:
            large = 'regression-test/suites/x/large.groovy'
            helper = 'regression-test/framework/Checks.groovy'
            target = 'regression-test/framework/QueryRunner.groovy'
            fixture = {
                'src/value.cpp': 'int mystery(int x) { return x; }',
                'regression-test/suites/x/seed.groovy': 'seed("select mystery(0)")\n',
                large: '// pad\n' * 15000 + 'compareQuery("select mystery(1)")\n',
                helper: '''class Checks {
 void seed(String query) { sql(query) }
 void compareQuery(String query) {
  acme.tools.QueryRunner.execute(ctx, query)
 }
}
''' + '// pad\n' * 12000,
                target: '''class QueryRunner {
 void seed() { execute(null, "unused") }
''' + '// pad\n' * 1600 + ''' static Object execute(Object ctx, PreparedStatement stmt) { return stmt }
 static Object execute(Object ctx, String statement) {
  return executeLocal(statement)
 }
 Object executeLocal(String text) { return client.execute(text) }
}
'''}
            report = fixtures.BusinessNavigationTest().report(directory, 'Wrong result', 'select mystery(1)', fixture)
            workspace = Path(directory) / 'workspace'; origin = workspace / 'inputs/business/source.json'
            origin.write_text(json.dumps(report)); runner = fragments.TestFragmentNavigationTest()
            q = next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['path'] == large)
            runner.resolve(workspace, origin, q)
            feedback = hypothesis_feedback(workspace, 'business', origin, sha256_file(origin))
            q = next(q for q in feedback['continuation_proposals'] if q['question_kind'] == 'inspect_fragment_test_helper')
            runner.resolve(workspace, origin, q, feedback['action_parent_sha256'])
            feedback = hypothesis_feedback(workspace, 'business', origin, sha256_file(origin))
            q = next(q for q in feedback['continuation_proposals'] if q['path'] == target)
            self.assertEqual(1, q['written_dependency']['helper_invocations'][0]['query_argument_index'])
            self.assertEqual('acme.tools.QueryRunner', q['written_dependency']['written_qualifier'])
            self.assertEqual('groovy_declaration', q['fragment_request']['fragments'][0]['match_kind'])
            self.assertEqual([{'index': 1, 'written_type': 'String'}], q['fragment_request']['fragments'][0]['parameter_hints'])
            runner.resolve(workspace, origin, q, feedback['action_parent_sha256'])
            feedback = hypothesis_feedback(workspace, 'business', origin, sha256_file(origin))
            review = next(r for r in feedback['written_helper_reviews'] if r['path'] == target)
            self.assertEqual('statement', review['invocation_mapping_candidates'][0]['candidate_parameter'])
            self.assertEqual(2, review['declaration_locator']['declaration_count'])
            self.assertEqual('exact_read_declaration_body', review['written_declaration_evidence']['status'])
            next_q = next(q for q in feedback['continuation_proposals'] if q['written_dependency']['target_symbol'] == 'executeLocal')
            self.assertEqual(target, next_q['path'])
            self.assertEqual(review['blob_id'], next_q['blob_id'])
            self.assertFalse(review['required_test_authority'] or review['golden_binding'])
            self.assertFalse(review['invocation_mapping_candidates'][0]['runtime_value_flow_verified'])


if __name__ == '__main__':
    unittest.main()
