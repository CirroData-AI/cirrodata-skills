import unittest

from cirrodata_skills.deferred_source_navigation import deferred_type_requests
from cirrodata_skills.java_written_types import signature_users


class InspectedDependencyReuseTest(unittest.TestCase):
    def entries(self):
        return [
            {'path': 'tree/Node.java', 'blob_id': 'a' * 40, 'methods': [],
             'inspected_owner_type': 'tree.Node', 'signature_user_candidates': [
                 {'path': 'rules/Visitor.java', 'symbol': 'visit', 'target_line': 10,
                  'type_name': 'Node', 'signature': 'void visit(Node n) {', 'reference_roles': []}]},
            {'path': 'rules/Visitor.java', 'blob_id': 'b' * 40,
             'methods': [{'symbol': 'visit', 'line': 10, 'body_sha256': 'c' * 64}]}]

    def test_exact_inspected_body_is_retained_as_unknown_fact_not_requeried(self):
        entries = self.entries()
        rows, stats = deferred_type_requests(entries, lambda path: self.fail('no new tree lookup'),
            declarations={'visit': [{'path': 'rules/Visitor.java', 'line': 10}]})
        self.assertEqual([], rows)
        self.assertEqual(0, stats['metadata_tree_lookups'])
        observed = stats['already_inspected_targets'][0]
        self.assertEqual('b' * 40, observed['blob_id'])
        self.assertEqual('c' * 64, observed['body_sha256'])
        self.assertFalse(observed['necessary_companion'])
        self.assertIn('unreviewed', observed['status'])

    def test_same_name_different_line_overload_or_file_read_does_not_suppress(self):
        for condition in ('different_line', 'missing_body_hash', 'null_body_hash', 'duplicate_index_anchor', 'conflicting_body'):
            entries = self.entries()
            metadata = [{'path': 'rules/Visitor.java', 'line': 10}]
            if condition == 'different_line': entries[1]['methods'][0]['line'] = 11
            elif condition == 'missing_body_hash': entries[1]['methods'][0].pop('body_sha256')
            elif condition == 'null_body_hash': entries[1]['methods'][0]['body_sha256'] = None
            elif condition == 'duplicate_index_anchor': metadata.append(dict(metadata[0]))
            else:
                entries.append({'path': 'rules/Visitor.java', 'blob_id': 'd' * 40,
                    'methods': [{'symbol': 'visit', 'line': 10, 'body_sha256': 'e' * 64}]})
            rows, stats = deferred_type_requests(entries, lambda path: 'b' * 40,
                declarations={'visit': metadata}, read_paths={'rules/Visitor.java'})
            self.assertEqual(1, len(rows), condition)
            self.assertEqual([], stats['already_inspected_targets'], condition)
            self.assertEqual('inspected_lexically_member_not_bound', rows[0]['written_dependency']['target_initial_read_status'])

    def test_multiple_entry_records_union_bound_factory_members(self):
        entries = [{'path': 'entry/Factory.java', 'blob_id': 'a' * 40, 'methods': [{'symbol': 'run'}]},
                   {'path': 'store/Registry.java', 'blob_id': 'b' * 40, 'methods': [{'symbol': 'lookup'}]},
                   {'path': 'store/Registry.java', 'blob_id': 'b' * 40, 'methods': [{'symbol': 'other'}]}]
        records = [{'source_path': 'entry/Factory.java', 'source_method': 'run',
                    'receiver_binding': 'written_factory_declared_return_not_runtime_type',
                    'path': 'store/Registry.java', 'referenced_members': ['lookup']}]
        rows, stats = deferred_type_requests(entries, lambda path: self.fail('observed lookup is not lost'),
            written_companions=records)
        self.assertEqual([], rows)
        self.assertEqual(0, stats['metadata_tree_lookups'])

    def test_real_base_clause_not_generic_bound_produces_subtype_candidate(self):
        declarations = [
            {'path': 'rules/Guard.java', 'name': 'Guard', 'kind': 'class', 'line': 2,
             'signature': 'class Guard<T extends Noise> extends Walker<T> implements Checker, Marker {'},
            {'path': 'rules/Named.java', 'name': 'Named', 'kind': 'class', 'line': 3,
             'signature': 'class Named<T extends Walker> extends Other {'},
            {'path': 'rules/Broken.java', 'name': 'Broken', 'kind': 'class', 'line': 4,
             'signature': 'class Broken<T extends Walker extends Other {'},
        ]
        for name, relation in (('Walker', 'extends'), ('Checker', 'implements'), ('Marker', 'implements')):
            rows, truncated = signature_users(declarations, name, 'base/' + name + '.java')
            self.assertEqual(['rules/Guard.java'], [r['path'] for r in rows])
            self.assertEqual(relation, rows[0]['reference_roles'][0]['declaration_relation'])
            self.assertFalse(rows[0]['qualified_type_verified'])
            self.assertFalse(truncated)
        self.assertEqual([], signature_users(declarations, 'Noise', 'base/Noise.java')[0])

    def test_cross_file_helper_keeps_invocations_and_only_rejects_positive_count_mismatch(self):
        helper = {'path': 'tests/case.groovy', 'blob_id': 'a' * 40, 'candidates': [
            {'helper': 'compareQuery', 'line': 8, 'query_sha256': 'b' * 64,
             'written_argument_count': 2, 'query_argument_index': 1, 'receiver': 'framework',
             'invocation_form': 'written_method'}]}
        declarations = {'compareQuery': [
            {'path': 'framework/One.groovy', 'line': 2, 'signature': 'void compareQuery(String query) {'},
            {'path': 'framework/Two.groovy', 'line': 3, 'signature': 'def compareQuery = { expected, query ->'},
            {'path': 'framework/Dynamic.groovy', 'line': 4, 'signature': 'void compareQuery(Object... args) {'}]}
        rows, stats = deferred_type_requests([], lambda path: 'c' * 40,
            helper_entries=[helper], declarations=declarations)
        self.assertEqual({'framework/Two.groovy', 'framework/Dynamic.groovy'}, {r['path'] for r in rows})
        self.assertEqual('helper_written_argument_count_mismatch', stats['gaps'][0]['status'])
        self.assertEqual('framework', rows[0]['written_dependency']['helper_invocations'][0]['receiver'])
        self.assertTrue(all(not r['written_dependency']['necessary_companion'] for r in rows))

    def test_unknown_repeated_helper_count_does_not_discard_overload(self):
        helper = {'path': 'tests/case.groovy', 'blob_id': 'a' * 40, 'candidates': [
            {'helper': 'compareQuery', 'line': 8, 'query_sha256': 'b' * 64, 'written_argument_count': 2},
            {'helper': 'compareQuery', 'line': 9, 'query_sha256': 'c' * 64}]}
        declarations = {'compareQuery': [{'path': 'framework/One.groovy', 'line': 2,
                                           'signature': 'void compareQuery(String query) {'}]}
        rows, stats = deferred_type_requests([], lambda path: 'd' * 40,
            helper_entries=[helper], declarations=declarations)
        self.assertEqual(1, len(rows))
        self.assertEqual([], stats['gaps'])
