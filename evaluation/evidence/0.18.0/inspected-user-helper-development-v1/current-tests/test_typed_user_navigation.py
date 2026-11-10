import tempfile
import unittest

from cirrodata_skills.java_written_types import formal_types, signature_users
from cirrodata_skills.java_entry_navigation import entry_evidence
from cirrodata_skills.deferred_source_navigation import deferred_type_requests
from tests import test_business_navigation as fixtures


class TypedUserNavigationTest(unittest.TestCase):
    def test_balanced_generic_formals_keep_outer_type_not_substitution(self):
        result = formal_types('public R visit(Node<? extends Plan> node, final Map<String, List<Plan>> context) {')
        self.assertEqual(['Node', 'Map'], [r['outer_type'] for r in result])
        self.assertEqual('Map<String, List<Plan>>', result[1]['written_type'])
        self.assertTrue(all(not r['generic_arguments_resolved'] for r in result))

    def test_unsupported_or_truncated_formals_remain_unknown(self):
        for signature in ('void f(@Nullable Node n)', 'void f(Node... n)',
                          'void f(Map<A, B n)', 'void f(Node[] n)',
                          'void f(Node n = null)', 'void f(Node n',
                          'void f(Node n,, Node b)', 'void f(Node n)'.replace('Node', 'N<' * 5 + 'T' + '>' * 5)):
            self.assertIsNone(formal_types(signature), signature)

    def test_generic_receiver_and_explicit_super_preserve_names_without_dispatch(self):
        text = '''package api; import tree.Node; import tree.PlanVisitor; import rules.Parent;
class Child extends Parent {
 @Override
 public <R, C> R accept(PlanVisitor<R, C> visitor, C context) {
   visitor.visitNode(this, context); context.unknown();
   return super.accept(visitor, context);
 }
}'''
        value = entry_evidence(text, 'Child', member_names=['accept'], include_overrides=False)
        self.assertEqual(['tree.PlanVisitor'], [r['target_qualified_name'] for r in value['receivers']])
        self.assertIn('generic_receiver_type_unresolved:C', value['gaps'])
        self.assertEqual(['accept'], value['parents'][0]['referenced_members'])
        self.assertEqual(2, value['parents'][0]['explicit_super_calls'][0]['written_argument_count'])
        self.assertFalse(value['parents'][0]['dispatch_verified'])

    def test_shadowed_generic_receiver_and_wildcard_import_do_not_bind(self):
        text = '''package api; import tree.*;
class Node { @Override
 public Object accept(PlanVisitor<R, C> visitor) {
  Object visitor = other; return visitor.visitNode(this);
 }
}'''
        value = entry_evidence(text, 'Node')
        self.assertEqual([], value['receivers'])
        self.assertIn('ambiguous_or_shadowed_receiver:visitor', value['gaps'])

    def test_reverse_users_require_formal_or_return_not_method_spelling(self):
        declarations = [
            {'path': 'rules/Walker.java', 'name': 'visitNode', 'line': 3,
             'signature': 'public Object visitNode(Node<? extends Plan> node, Context ctx) {'},
            {'path': 'store/Factory.java', 'name': 'create', 'line': 8, 'signature': 'public Node create(Context ctx) {'},
            {'path': 'store/Dropper.java', 'name': 'remove', 'line': 4, 'signature': 'public void remove(Node node) {'},
            {'path': 'wrong/Named.java', 'name': 'visitNode', 'line': 3, 'signature': 'public void visitNode(Other node) {'},
            {'path': 'native/Node.cpp', 'name': 'create', 'line': 1, 'signature': 'Node create() {'},
        ]
        rows, truncated = signature_users(declarations, 'Node', 'tree/Node.java')
        self.assertEqual({'rules/Walker.java', 'store/Factory.java', 'store/Dropper.java'}, {r['path'] for r in rows})
        self.assertFalse(truncated)
        self.assertTrue(all(not r['qualified_type_verified'] and not r['necessary_companion'] for r in rows))
        rows, truncated = signature_users(declarations, 'Node', 'tree/Node.java', limit=1)
        self.assertTrue(truncated)
        self.assertEqual(1, len(rows))

    def test_reverse_user_questions_share_budget_and_never_grant_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong', 'SHOW NEBULAS;', {
                'api/ShowNebulasCommand.java': '''package api; class ShowNebulasCommand {
 @Override
 public void run() {}
}''',
                'rules/Reader.java': '''package rules; import api.ShowNebulasCommand; class Reader {
 public void inspect(ShowNebulasCommand node) {}
}''',
                'rules/Noise.java': 'package rules; class Noise { public void inspectOther(Object node) {} }',
            })
            entries = report['budget']['business_navigation']['entry_method_evidence']
            users = [r for entry in entries for r in entry.get('signature_user_candidates', [])]
            self.assertEqual(['rules/Reader.java'], [r['path'] for r in users])
            questions = report['budget']['hypothesis_schedule']['query_proposals']
            selected = next(q for q in questions if q['path'] == 'rules/Reader.java')
            self.assertFalse(selected['written_dependency']['type_reference_evidence']['qualified_type_verified'])
            self.assertLessEqual(len(questions), 8)
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])
            self.assertNotIn('rules/Noise.java', [q['path'] for q in questions])

    def test_missing_reverse_target_and_budget_leave_explicit_gaps(self):
        users = [{'path': f'rules/User{i}.java', 'symbol': 'visit', 'target_line': 2,
                  'type_name': 'Node', 'signature': 'void visit(Node n) {', 'reference_roles': []}
                 for i in range(16)]
        entry = {'path': 'tree/Node.java', 'blob_id': 'a' * 40, 'methods': [],
                 'inspected_owner_type': 'tree.Node', 'signature_user_candidates': users}
        rows, stats = deferred_type_requests([entry], lambda path: None, limit=2)
        self.assertEqual([], rows)
        self.assertEqual(2, stats['metadata_tree_lookups'])
        self.assertTrue(stats['candidates_truncated'])
        self.assertTrue(all(r['status'] == 'exact_tree_file_unavailable' for r in stats['gaps']))

    def test_high_fanout_reverse_type_does_not_pick_alphabetical_targets(self):
        entry = {'path': 'tree/Node.java', 'blob_id': 'a' * 40, 'methods': [],
                 'inspected_owner_type': 'tree.Node', 'signature_user_candidates_truncated': True,
                 'signature_user_candidates': [{'path': 'first/Alphabetical.java'}]}
        rows, stats = deferred_type_requests([entry], lambda path: self.fail('high fanout must not read'))
        self.assertEqual([], rows)
        self.assertEqual(0, stats['metadata_tree_lookups'])
        self.assertEqual('reverse_type_fanout_requires_discriminator', stats['gaps'][0]['status'])
