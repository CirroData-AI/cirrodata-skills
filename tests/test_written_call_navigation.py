import tempfile
import unittest

from cirrodata_skills.java_call_arity import argument_count, parameter_count
from cirrodata_skills.java_entry_navigation import entry_evidence
from tests import test_business_navigation as fixtures


class WrittenCallNavigationTest(unittest.TestCase):
    def test_literal_nested_calls_and_array_arguments_keep_written_count(self):
        for call, expected in [('f()', 0), ('f("a,b")', 1), ('f(\'x\', nested(a,b))', 2),
                               ('f(rows[i], /* comma , */ other())', 2)]:
            self.assertEqual(expected, argument_count(call, call.index('(')), call)

    def test_unbalanced_generics_lambdas_and_large_expressions_stay_unknown(self):
        for call in ('f(a,)', 'f(a,,b)', 'f(a]', 'f(new Box<A,B>())', 'f(x -> x)',
                     'f(new int[]{1,2})', 'f(' + 'a' * 1026 + ')'):
            self.assertIsNone(argument_count(call, call.index('(')), call)
        self.assertIsNone(parameter_count('void f(String... values) {'))
        self.assertIsNone(parameter_count('void f(Map<A,B> values) {'))

    def test_unique_fixed_count_selects_a_body_without_claiming_dispatch(self):
        text = '''package lib; import service.Auth;
class Registry {
 public void lookup(String db, String name) { Auth auth = null; auth.check(); }
 public void lookup(long id) { throw new RuntimeException(); }
}'''
        value = entry_evidence(text, 'Registry', member_names=['lookup'], include_overrides=False,
                               member_arities={'lookup': [2]})
        self.assertEqual(['lookup'], [r['symbol'] for r in value['methods']])
        self.assertEqual(2, value['methods'][0]['declaration_parameter_count'])
        self.assertEqual([2], value['methods'][0]['written_argument_counts'])
        self.assertEqual(['check'], [r['member'] for r in value['receivers']])
        self.assertTrue(all(not r['dispatch_verified'] and not r['necessary_companion'] for r in value['receivers']))
        self.assertIn('overloaded_entry_member_not_resolved:lookup',
            entry_evidence(text, 'Registry', member_names=['lookup'], include_overrides=False)['gaps'])

    def test_same_count_varargs_or_conflicting_counts_do_not_resolve_overloads(self):
        for signatures, counts in [(['String a', 'long a'], [1]),
                                    (['String a', 'String... a'], [1]),
                                    (['String a', 'String a, String b'], [1, 2])]:
            text = 'package api; class Registry {' + ''.join(' public void lookup(' + s + ') {}' for s in signatures) + '}'
            value = entry_evidence(text, 'Registry', member_names=['lookup'], include_overrides=False,
                                   member_arities={'lookup': counts})
            self.assertEqual([], value['methods'])
            self.assertIn('overloaded_entry_member_not_resolved:lookup', value['gaps'])
        with self.assertRaises(ValueError):
            entry_evidence(text, 'Registry', member_arities={'lookup': [True]})

    def test_repeated_unknown_call_cannot_inherit_another_calls_exact_count(self):
        text = '''package api; import lib.Registry;
class Entry { @Override
 public void run(Registry r) { r.lookup(1); r.lookup(x -> x); }
}'''
        value = entry_evidence(text, 'Entry')
        receiver = next(r for r in value['receivers'] if r['member'] == 'lookup')
        self.assertEqual({}, receiver['referenced_member_arities'])
        self.assertFalse(receiver['dispatch_verified'])

    def test_explicit_field_receiver_and_local_call_preserve_nested_argument_count(self):
        text = '''package api; import lib.Registry;
class Entry { private Registry r; @Override
 public void run() { this.r.lookup("a", nested()); helper("a,b"); }
 private Object nested() { return null; }
 private void helper(String a) {}
 private void helper(String a, String b) {}
}'''
        value = entry_evidence(text, 'Entry')
        receiver = next(r for r in value['receivers'] if r['member'] == 'lookup')
        self.assertEqual({'lookup': [2]}, receiver['referenced_member_arities'])
        helper = next(r for r in value['methods'] if r['symbol'] == 'helper')
        self.assertEqual(1, helper['declaration_parameter_count'])

    def test_business_chain_passes_count_to_import_bound_overloaded_target(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong', 'SHOW NEBULAS;', {
                'api/ShowNebulasCommand.java': '''package api; import lib.Registry;
class ShowNebulasCommand { @Override
 public void run(Registry registry) { registry.lookup("db", current()); }
 private String current() { return null; }
}''',
                'lib/Registry.java': '''package lib; import service.Auth;
class Registry {
 public void lookup(String db, String name) { Auth auth = null; auth.check(); }
 public void lookup(long id) {}
}''',
                'service/Auth.java': 'package service; class Auth { public void check() {} }',
            })
            evidence = report['budget']['business_navigation']
            target = next(r for r in evidence['written_receiver_companions'] if r['path'] == 'lib/Registry.java')
            self.assertEqual({'lookup': [2]}, target['referenced_member_arities'])
            entry = next(r for r in evidence['entry_method_evidence'] if r['path'] == 'lib/Registry.java')
            self.assertEqual(['lookup'], [r['symbol'] for r in entry['methods']])
            self.assertIn('service/Auth.java', [r['path'] for r in report['files']])
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)

    def test_explicit_this_field_does_not_bind_shadowing_parameter_type(self):
        text = '''package api; import lib.Registry; import wrong.Other;
class Entry { private Registry r; @Override
 public void run(Other r) { this.r.lookup(1); }
}'''
        value = entry_evidence(text, 'Entry')
        self.assertEqual(['lib.Registry'], [r['target_qualified_name'] for r in value['receivers']])

    def test_throw_construction_is_distinct_from_ordinary_objects_not_an_exclusion(self):
        text = '''package api; import lib.Failure; import lib.Store;
class Entry { @Override
 public void run() { new Store(); throw new Failure(); }
}'''
        value = entry_evidence(text, 'Entry')
        roles = {r['target_type']: r['construction_role'] for r in value['receivers']}
        self.assertEqual({'Failure': 'thrown_value', 'Store': 'ordinary_constructed_value'}, roles)
        self.assertTrue(all(not r['necessary_companion'] for r in value['receivers']))

    def test_thrown_dependency_becomes_bounded_question_without_taking_business_slot(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong', 'SHOW NEBULAS;', {
                'api/ShowNebulasCommand.java': '''package api; import lib.Registry;
class ShowNebulasCommand { @Override
 public void run(Registry registry) { registry.lookup("db", current()); }
 private String current() { return null; }
}''',
                'lib/Registry.java': '''package lib; import service.Failure;
class Registry {
 public void lookup(String db, String name) { throw new Failure(); }
 public void lookup(long id) {}
}''',
                'service/Failure.java': 'package service; class Failure {}',
            })
            evidence = report['budget']['business_navigation']
            entry = next(r for r in evidence['entry_method_evidence'] if r['path'] == 'lib/Registry.java')
            deferred = entry['deferred_type_candidates'][0]
            self.assertEqual('service/Failure.java', deferred['path'])
            self.assertEqual('thrown_constructor_not_business_target', deferred['deferred_reason'])
            self.assertFalse(deferred['necessary_companion'])
            self.assertNotIn('service/Failure.java', [r['path'] for r in evidence['written_receiver_companions']])
            questions = report['budget']['deferred_written_dependencies']['candidates']
            self.assertIn('service/Failure.java', [r['path'] for r in questions])
            self.assertLessEqual(report['budget']['deferred_written_dependencies']['metadata_tree_lookups'], 8)
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])
