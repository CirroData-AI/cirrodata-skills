import unittest

from cirrodata_skills.java_entry_navigation import entry_evidence


class JavaLocalCallsTest(unittest.TestCase):
    def test_method_limit_cannot_be_increased(self):
        with self.assertRaises(ValueError):
            entry_evidence('class C {}', 'C', max_methods=9)

    def test_constructor_helper_and_method_reference_retain_exact_chain(self):
        text = '''package api; import rules.ResolveFields;
class Factory { Builder create() { return new Builder(); } }
class Builder {
 public Builder() { prepare(); }
 private void prepare() { schedule(Builder::rules); }
 private static Object rules() { return new ResolveFields(); }
 private Object unrelated() { return new Hidden(); }
}'''
        value = entry_evidence(text, 'Builder')
        self.assertEqual(['<init>', 'prepare', 'rules'], [m['symbol'] for m in value['methods']])
        self.assertEqual([0, 1, 2], [m['local_depth'] for m in value['methods']])
        self.assertEqual(['rules.ResolveFields'], [r['target_qualified_name'] for r in value['receivers']])
        self.assertEqual('<init>', value['receivers'][0]['member'])
        self.assertFalse(value['receivers'][0]['dispatch_verified'])
        self.assertTrue(all(not edge['execution_verified'] for edge in value['local_calls']))

    def test_resolved_local_helpers_are_not_attributed_to_the_parent(self):
        text = '''package api; class Builder extends Parent {
 @Override
 public void run() { helper(); }
 private void helper() {}
}'''
        value = entry_evidence(text, 'Builder')
        self.assertEqual(['run'], value['parents'][0]['referenced_members'])

    def test_overload_depth_cycles_and_external_calls_are_not_solved(self):
        text = '''package api; class Builder {
 @Override
 public void run() { first(); overloaded(value); external.missing(); }
 private void first() { second(); run(); }
 private void second() { third(); }
 private void third() { unsafe(); }
 private void overloaded(int x) {}
 private void overloaded(String x) {}
}'''
        value = entry_evidence(text, 'Builder')
        self.assertEqual(['run', 'first', 'second'], [m['symbol'] for m in value['methods']])
        self.assertIn('overloaded_entry_member_not_resolved:overloaded', value['gaps'])
        self.assertIn('local_call_depth_limit:third', value['gaps'])
        self.assertEqual([], value['receivers'])

    def test_explicit_member_does_not_seed_constructor_or_sibling_type(self):
        text = '''package api; import lib.SideEffect;
class Builder {
 public Builder() { new SideEffect(); }
 public void read() { same(); }
 private void same() {}
 class Nested { public void same() { new SideEffect(); } }
}'''
        value = entry_evidence(text, 'Builder', member_names=['read'], include_overrides=False)
        self.assertEqual(['read', 'same'], [m['symbol'] for m in value['methods']])
        self.assertEqual([], value['receivers'])

    def test_ambiguous_constructor_and_quoted_calls_remain_unknown(self):
        text = '''package api; import lib.Noise;
class Factory { Builder create() { return new Builder(); } }
class Builder {
 public Builder() { new Noise(); }
 public Builder(int ignored) { new Noise(); }
 @Override
 public void run() { String ignored = "hidden()"; /* hidden(); */ }
 private void hidden() { new Noise(); }
}'''
        value = entry_evidence(text, 'Builder')
        self.assertEqual(['run'], [m['symbol'] for m in value['methods']])
        self.assertIn('overloaded_entry_member_not_resolved:<init>', value['gaps'])
        self.assertEqual([], value['receivers'])

    def test_unconstructed_entry_does_not_expand_constructor_utility_work(self):
        text = '''package api; import lib.PatternUtility;
class Builder {
 public Builder() { new PatternUtility(); }
 @Override
 public void run() {}
}'''
        value = entry_evidence(text, 'Builder')
        self.assertEqual(['run'], [m['symbol'] for m in value['methods']])
        self.assertEqual([], value['receivers'])
