import tempfile
import unittest

from cirrodata_skills.java_entry_navigation import entry_evidence
from tests import test_business_navigation as fixtures


class InheritedCallCandidatesTest(unittest.TestCase):
    def test_missing_local_calls_are_deferred_parent_member_questions(self):
        text = '''package api; import lib.Parent;
class Entry extends Parent {
 @Override
 public void run() { this.check("db"); drop(current()); }
 private String current() { return null; }
}'''
        value = entry_evidence(text, 'Entry', member_names=['run'], include_overrides=False)
        self.assertEqual([], value['parents'])
        parent = value['inherited_parent_candidates'][0]
        self.assertEqual('lib.Parent', parent['target_qualified_name'])
        self.assertEqual(['check', 'drop'], parent['referenced_members'])
        self.assertEqual({'check': [1], 'drop': [1]}, parent['referenced_member_arities'])
        self.assertTrue(all(not r['execution_verified'] and not r['necessary_companion']
                            for r in parent['inherited_call_candidates']))

    def test_static_import_local_override_and_nested_classes_cannot_borrow_parent(self):
        text = '''package api; import lib.Parent; import static utils.Checks.check;
class Entry extends Parent {
 @Override
 public void run() {
   check(); own(); new Thing();
   class Inner { void run() { unrelated(); } }
   new Worker() { void run() { alsoUnrelated(); } };
 }
 private void own() {}
}'''
        value = entry_evidence(text, 'Entry', member_names=['run'], include_overrides=False)
        self.assertEqual([], value['inherited_parent_candidates'])
        self.assertIn('bare_call_static_import_ambiguous:check', value['gaps'])

    def test_explicit_this_survives_static_wildcard_but_bare_call_stays_unknown(self):
        text = '''package api; import static utils.Checks.*;
class Entry extends Parent { @Override
 public void run() { check(); this.check(); }
}'''
        value = entry_evidence(text, 'Entry')
        candidates = value['inherited_parent_candidates'][0]['inherited_call_candidates']
        self.assertEqual(['explicit_this'], [r['receiver'] for r in candidates])
        self.assertIn('bare_call_static_import_ambiguous:check', value['gaps'])

    def test_no_declared_parent_does_not_invent_a_file_or_type(self):
        value = entry_evidence('package api; class Entry { @Override\n public void run() { check(); } }', 'Entry')
        self.assertEqual([], value['inherited_parent_candidates'])
        self.assertEqual([], value['parents'])

    def test_abstract_local_member_is_not_mistaken_for_an_inherited_implementation(self):
        text = '''package api; abstract class Entry extends Parent { @Override
 public void run() { this.doRun(); metadata(); }
 protected abstract void doRun();
 public abstract Object metadata();
}'''
        value = entry_evidence(text, 'Entry')
        self.assertEqual([], value['inherited_call_candidates'])
        self.assertEqual([], value['inherited_parent_candidates'])

    def test_overload_uncertainty_and_shared_followup_budget_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong', 'SHOW NEBULAS;', {
                'api/ShowNebulasCommand.java': '''package api; import lib.Registry;
class ShowNebulasCommand { @Override
 public void run(Registry registry) { registry.lookup(); }
}''',
                'lib/Registry.java': '''package lib; import deep.Parent;
class Registry extends Parent {
 public void lookup() { this.check("db"); this.remove("db"); }
}''',
                'deep/Parent.java': '''package deep; class Parent {
 public void check(String db) {}
 public void remove(String db) {}
 public void remove(long id) {}
}''',
                'wrong/Parent.java': 'package wrong; class Parent { public void check(String db) {} }',
            })
            budget = report['budget']
            self.assertNotIn('deep/Parent.java', [r['path'] for r in report['files']])
            questions = budget['deferred_written_dependencies']['candidates']
            question = next(r for r in questions if r['path'] == 'deep/Parent.java')
            self.assertEqual('check', question['written_dependency']['target_symbol'])
            self.assertFalse(question['written_dependency']['runtime_dispatch_verified'])
            self.assertTrue(question['written_dependency']['inherited_call_candidates'])
            self.assertNotIn('wrong/Parent.java', [r['path'] for r in questions])
            self.assertIn('inherited_member_missing_or_overloaded',
                          [r['status'] for r in budget['deferred_written_dependencies']['gaps']])
            self.assertLessEqual(budget['deferred_written_dependencies']['metadata_tree_lookups'], 8)
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])

    def test_candidate_overflow_is_visible_not_an_unbounded_call_graph(self):
        text = 'package api; class Entry extends Parent { @Override\n public void run() {'
        text += ''.join(f'this.check{i}();' for i in range(10)) + '} }'
        value = entry_evidence(text, 'Entry')
        self.assertEqual(8, len(value['inherited_call_candidates']))
        self.assertIn('inherited_call_candidate_limit', value['gaps'])

    def test_exact_read_body_is_reused_but_mismatched_count_is_not_accepted(self):
        from cirrodata_skills.deferred_source_navigation import deferred_type_requests
        record = {'path': 'api/Parent.java', 'symbol': 'Parent', 'target_line': 1,
            'source_method': 'run', 'source_line': 2, 'expected_qualified_name': 'api.Parent',
            'referenced_members': ['check'], 'referenced_member_arities': {'check': [1]},
            'deferred_reason': 'inherited_member_ownership_not_resolved'}
        entry = {'path': 'api/Entry.java', 'blob_id': 'a' * 40,
            'methods': [{'symbol': 'run', 'line': 2}], 'deferred_type_candidates': [record]}
        declarations = {'check': [{'path': record['path'], 'line': 3, 'signature': 'void check() {'}]}
        queries, stats = deferred_type_requests([entry], lambda path: self.fail('count mismatch'),
                                               declarations=declarations)
        self.assertEqual([], queries)
        self.assertEqual('inherited_member_written_argument_count_mismatch', stats['gaps'][0]['status'])
        declarations['check'][0]['signature'] = 'void check(String db) {'
        read = {'path': record['path'], 'blob_id': 'b' * 40,
                'methods': [{'symbol': 'check', 'line': 3, 'body_sha256': 'c' * 64}]}
        queries, stats = deferred_type_requests([entry, read], lambda path: self.fail('already read'),
                                               declarations=declarations)
        self.assertEqual([], queries)
        self.assertEqual('body_already_inspected_inherited_ownership_still_unreviewed',
                         stats['already_inspected_targets'][0]['status'])
