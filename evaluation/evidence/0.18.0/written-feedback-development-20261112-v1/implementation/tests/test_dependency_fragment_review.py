import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.dependency_fragment_review import reviewed_dependency_fragments
from cirrodata_skills.fragment_requests import LINE_VERSION
from cirrodata_skills.groovy_body_navigation import declaration_facts


class DependencyFragmentReviewTest(unittest.TestCase):
    def fixture(self):
        text = '''public void insert(long id, Item item) {
 if (!guard.allowed(id)) { throw new Denied(); }
 if (ready) { objects.put(id, item); } else { fallback.save(id, item); }
}
'''
        body = declaration_facts(text, 'insert', 1, language='.java')
        wanted = {'path': 'demo/Registry.java', 'line_start': 60, 'blob_id': 'a' * 40,
                  'anchor_symbol': 'insert', 'length': 8192, 'terms': ['insert']}
        question = {'id': 'q', 'hypothesis_id': 'h', 'path': wanted['path'], 'blob_id': wanted['blob_id'],
            'fragment_request': {'schema_version': LINE_VERSION, 'fragments': [wanted]},
            'written_dependency': {'state_relation_evidence': {'target_access': {
                'body_sha256': body['body_sha256'], 'field': 'objects', 'member': 'put', 'call_line': 62}}}}
        fragment = {**wanted, 'text': text, 'excerpt_sha256': hashlib.sha256(text.encode()).hexdigest()}
        rows = [{'hypothesis_id': 'h', 'events': [{'sequence': 2, 'fragment_report_sha256': 'f' * 64}]}]
        return question, rows, {'f' * 64: {'fragments': [fragment]}}

    def test_actual_guard_write_and_alternate_branch_are_retained_without_execution_claim(self):
        question, rows, reports = self.fixture()
        review = reviewed_dependency_fragments([question], rows, reports)[0]
        calls = {r['written_name']: r for r in review['written_method_evidence']['calls']}
        self.assertEqual('condition', calls['guard.allowed']['written_branch_context'][0]['position'])
        self.assertEqual('then', calls['objects.put']['written_branch_context'][0]['position'])
        self.assertEqual('else', calls['fallback.save']['written_branch_context'][0]['position'])
        self.assertEqual(['id', 'item'], calls['objects.put']['argument_identifiers'])
        self.assertTrue(review['state_target_body_matches_written_edge'])
        self.assertFalse(review['authorization_reachability_verified'] or review['necessary_companion'])
        self.assertFalse(review['source_target_keys_verified'] or review['required_test_authority'])
        comparison = next(q for q in review['evidence_driven_questions'] if q['kind'] == 'state_key_and_guard_countercheck')
        self.assertEqual('objects.put', comparison['target_written_call']['written_name'])

    def test_unread_wrong_blob_range_and_terms_cannot_borrow_method_facts(self):
        question, rows, reports = self.fixture()
        self.assertEqual([], reviewed_dependency_fragments([question], rows, {}))
        for key, value in [('blob_id', 'b' * 40), ('line_start', 61), ('terms', ['other']), ('length', 100)]:
            changed = copy.deepcopy(reports)
            changed['f' * 64]['fragments'][0][key] = value
            self.assertEqual([], reviewed_dependency_fragments([question], rows, changed))

    def test_body_mismatch_or_truncation_does_not_bind_state_edge(self):
        question, rows, reports = self.fixture()
        question['written_dependency']['state_relation_evidence']['target_access']['body_sha256'] = '0' * 64
        self.assertFalse(reviewed_dependency_fragments([question], rows, reports)[0]['state_target_body_matches_written_edge'])
        fragment = reports['f' * 64]['fragments'][0]
        fragment['text'] = fragment['text'][:-3]
        fragment['excerpt_sha256'] = hashlib.sha256(fragment['text'].encode()).hexdigest()
        review = reviewed_dependency_fragments([question], rows, reports)[0]
        self.assertNotEqual('exact_read_declaration_body', review['written_method_evidence']['status'])
        self.assertFalse(review['state_target_body_matches_written_edge'])

    def test_drift_rejected_and_duplicate_events_do_not_inflate_evidence(self):
        question, rows, reports = self.fixture()
        rows[0]['events'].append(rows[0]['events'][0])
        self.assertEqual(1, len(reviewed_dependency_fragments([question], rows, reports)))
        reports['f' * 64]['fragments'][0]['text'] += ' changed'
        with self.assertRaises(ValueError):
            reviewed_dependency_fragments([question], rows, reports)

    def test_same_named_state_call_at_another_line_cannot_borrow_target_binding(self):
        question, rows, reports = self.fixture()
        question['written_dependency']['state_relation_evidence']['target_access']['call_line'] = 61
        review = reviewed_dependency_fragments([question], rows, reports)[0]
        comparison = next(q for q in review['evidence_driven_questions'] if q['kind'] == 'state_key_and_guard_countercheck')
        self.assertIsNone(comparison['target_written_call'])

    def test_strings_comments_unbraced_and_nested_conditions_never_become_guard_proofs(self):
        text = '''public void run() {
 String x = "if(fake) { objects.put(1,null); }";
 // if(comment) { objects.put(1,null); }
 if (enabled) write();
 if (a) { if (b) { write(); } }
}'''
        body = declaration_facts(text, 'run', 1, language='.java')
        self.assertIn('unbraced_branch_extent_unresolved', body['written_branch_gaps'])
        calls = [c for c in body['calls'] if c['symbol'] == 'write']
        self.assertEqual(2, len(calls))
        self.assertEqual([], calls[0]['written_branch_context'])
        self.assertEqual(2, len(calls[1]['written_branch_context']))
        self.assertTrue(all(not c['execution_verified'] for c in calls[1]['written_branch_context']))

    def test_fluent_guard_call_is_preserved_but_receiver_type_is_unknown(self):
        text = '''public void run(Context ctx) {
 if (!Env.current().manager().check(ctx, key)) { fail(); }
}'''
        body = declaration_facts(text, 'run', 1, language='.java')
        calls = {r['written_name']: r for r in body['calls']}
        self.assertEqual({'Env.current', '.manager', '.check', 'fail'}, set(calls))
        self.assertEqual('fluent_receiver_unresolved', calls['.check']['receiver_binding'])
        self.assertEqual('condition', calls['.check']['written_branch_context'][0]['position'])

    def test_status_reuses_completed_exact_state_read_without_source_or_workspace_writes(self):
        from tests.test_business_navigation import BusinessNavigationTest
        from cirrodata_skills.investigation_proposals import prepare_proposal
        from cirrodata_skills.investigation_cycle import append_action
        from cirrodata_skills.investigation_session import inspect_next
        from cirrodata_skills.investigation_feedback import hypothesis_feedback
        from cirrodata_skills.repair_cycle_bootstrap import sha256_file
        with tempfile.TemporaryDirectory() as directory:
            report = BusinessNavigationTest().report(directory, 'Nebula visibility is wrong', 'SHOW NEBULAS;', {
                'api/ShowNebulasCommand.java': '''package api; import engine.Registry;
class ShowNebulasCommand {
 private Registry registry;
 @Override public void run() { registry.read(1); }
}''',
                'engine/Registry.java': '''package engine; class Registry {
 private Map<Long, Item> objects;
 public Item read(long id) { return objects.get(id); }
 public void insert(long id, Item item) { if (ready) { objects.put(id, item); } }
}''',
            })
            workspace = Path(directory) / 'workspace'
            source = workspace / 'inputs/business/source.json'
            source.write_text(json.dumps(report))
            question = next(q for q in report['budget']['hypothesis_schedule']['query_proposals']
                            if q.get('written_dependency', {}).get('state_relation_evidence'))
            selection = prepare_proposal(workspace, 'business', source, sha256_file(source), question['id'])
            plan = append_action(workspace, 'business', Path(selection['action_request']))
            read = inspect_next(workspace, 'business', Path(selection['fragment_request']))
            response = source.parent / 'assessment.json'
            response.write_text(json.dumps({'outcome': 'inconclusive', 'fragment_report_sha256': read['sha256'],
                'observation': 'Same-field body observed; caller, keys and permission remain unknown.'}))
            append_action(workspace, 'business', response, parent_sha256=plan['sha256'])
            before = {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
            feedback = hypothesis_feedback(workspace, 'business', source, sha256_file(source))
            row = feedback['written_dependency_reviews'][0]
            self.assertTrue(row['state_target_body_matches_written_edge'])
            self.assertEqual(read['sha256'], row['fragment_report_sha256'])
            self.assertEqual('objects.put', row['written_method_evidence']['calls'][0]['written_name'])
            self.assertTrue(any(q['kind'] == 'state_key_and_guard_countercheck' for q in row['evidence_driven_questions']))
            self.assertFalse(row['necessary_companion'] or row['authorization_reachability_verified'])
            self.assertEqual([], feedback['allowed_files'])
            self.assertEqual([], feedback['required_tests'])
            self.assertEqual(before, {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()})
