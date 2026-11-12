import unittest

from cirrodata_skills.java_entry_navigation import entry_evidence
from cirrodata_skills.deferred_source_navigation import deferred_type_requests


class JavaStateNavigationTest(unittest.TestCase):
    def test_actual_shared_field_not_sibling_name_produces_lifecycle_questions(self):
        text = '''package demo; class Registry {
 private Map<Long, Item> objects;
 private Map<Long, Item> unrelated;
 public Item read(long id) { return objects.get(id); }
 public void create(Item item) { objects.put(item.id(), item); }
 public void delete(long id) { objects.remove(id); }
 public void namedCreate(Item item) { unrelated.put(item.id(), item); }
}'''
        value = entry_evidence(text, 'Registry', member_names=['read'], include_overrides=False)
        peers = value['state_peer_candidates']
        self.assertEqual({'create', 'delete'}, {r['symbol'] for r in peers})
        self.assertTrue(all(not r['state_relation_evidence']['runtime_effect_verified'] for r in peers))
        value.update(path='demo/Registry.java', blob_id='a' * 40)
        questions, stats = deferred_type_requests([value], lambda path: 'a' * 40)
        self.assertEqual({'create', 'delete'}, {r['written_dependency']['target_symbol'] for r in questions})
        self.assertTrue(all(not r['written_dependency']['necessary_companion'] for r in questions))
        self.assertLessEqual(stats['metadata_tree_lookups'], 8)

    def test_shadow_local_comments_strings_and_anonymous_class_do_not_supply_field_use(self):
        text = '''package demo; class Registry {
 private Map<Long, Item> objects;
 public Item read(long id) { return objects.get(id); }
 public void local(Map<Long, Item> objects) { objects.put(1, null); }
 public void stringOnly() { String x = "objects.remove(1)"; }
 public void nested() { new Other() { void run() { this.objects.remove(1); } }; }
}'''
        value = entry_evidence(text, 'Registry', member_names=['read'], include_overrides=False)
        self.assertEqual([], value['state_peer_candidates'])

    def test_explicit_this_is_not_shadowed_by_parameter_and_budget_is_visible(self):
        text = '''package demo; class Registry {
 private Map<Long, Item> objects;
 public Item read(long id) { return objects.get(id); }
 public void write(Map<Long, Item> objects) { this.objects.put(1, null); }
}'''
        value = entry_evidence(text, 'Registry', member_names=['read'], include_overrides=False)
        self.assertEqual(['write'], [p['symbol'] for p in value['state_peer_candidates']])

    def test_generic_override_and_foreach_receiver_are_written_not_runtime_dispatch(self):
        text = '''package demo; import api.Node; import api.Visitor;
class Walker {
 @Override
 public <R, C> R accept(Visitor<R, C> visitor, C context) { return visitor.visit(this, context); }
 public void walk(Node node) { for (Node child : node.children()) { child.accept(this, null); } }
}'''
        value = entry_evidence(text, 'Walker')
        self.assertEqual(['accept'], [r['symbol'] for r in value['methods']])
        self.assertEqual(['api.Visitor'], [r['target_qualified_name'] for r in value['receivers']])
        value = entry_evidence(text, 'Walker', member_names=['walk'], include_overrides=False)
        self.assertIn('accept', [r['member'] for r in value['receivers']])
        self.assertTrue(all(not r['dispatch_verified'] for r in value['receivers']))

    def test_generic_method_without_override_annotation_does_not_become_an_entry(self):
        value = entry_evidence('package demo; class Walker { public <R,C> R accept(Object visitor) { visitor.visit(); } }', 'Walker')
        self.assertEqual([], value['methods'])
