import unittest
import tempfile

from cirrodata_skills.java_entry_navigation import entry_evidence


class JavaEntryNavigationTest(unittest.TestCase):
    def test_independent_getter_is_not_starved_by_four_typed_utility_targets(self):
        from tests.test_business_navigation import BusinessNavigationTest
        with tempfile.TemporaryDirectory() as directory:
            sources = {
                'api/ShowNebulasCommand.java': '''package api;
class ShowNebulasCommand { @Override
 public void run(UtilityA a, UtilityB b, UtilityC c, UtilityD d) {
  a.lookup(); b.lookup(); c.lookup(); d.lookup(); ctx.getGrantAuth();
 }
}''',
                'api/Context.java': 'package api; class Context {\n public GrantAuth getGrantAuth() { return null; }\n}',
                'api/GrantAuth.java': 'package api; class GrantAuth {}',
            }
            sources.update({f'api/Utility{name}.java': f'package api; class Utility{name} {{ public void lookup() {{}} }}'
                            for name in 'ABCD'})
            report = BusinessNavigationTest().report(directory, 'Nebula objects leak',
                'SHOW NEBULAS; GRANT SELECT_PRIV ON t TO u;', sources)
            records = report['budget']['business_navigation']['getter_companions']
            self.assertIn('api/GrantAuth.java', [r['path'] for r in records])
            self.assertIn('api/GrantAuth.java', [r['path'] for r in report['files']])
            self.assertEqual([], report['required_tests'])

    def test_two_calls_to_same_type_preserve_both_member_names(self):
        from tests.test_business_navigation import BusinessNavigationTest
        with tempfile.TemporaryDirectory() as directory:
            report = BusinessNavigationTest().report(directory, 'Nebula visibility is wrong', 'SHOW NEBULAS;', {
                'api/ShowNebulasCommand.java': '''package api; import lib.Registry;
class ShowNebulasCommand { @Override
 public void run(Registry registry) { registry.prepare(); registry.lookup(); }
}''',
                'lib/Registry.java': '''package lib; import lib.Store;
class Registry {
 public void prepare() { Store data = other; data.warm(); }
 public void lookup() { Store data = other; data.read(); }
}''',
                'lib/Store.java': 'package lib; class Store { public void warm() {} public void read() {} }',
            })
            records = report['budget']['business_navigation']['written_receiver_companions']
            registry = next(r for r in records if r['path'] == 'lib/Registry.java')
            self.assertEqual(['lookup', 'prepare'], registry['referenced_members'])
            methods = report['budget']['business_navigation']['entry_method_evidence']
            self.assertEqual({'prepare', 'lookup'}, {m['symbol'] for row in methods
                if row['path'] == 'lib/Registry.java' for m in row['methods']})
            self.assertEqual([], report['allowed_files'])

    def test_getter_search_uses_selected_entry_body_not_unrelated_method(self):
        from tests.test_business_navigation import BusinessNavigationTest
        with tempfile.TemporaryDirectory() as directory:
            report = BusinessNavigationTest().report(directory, 'Nebula objects leak',
                'SHOW NEBULAS; GRANT SELECT_PRIV ON t TO u;', {
                    'api/ShowNebulasCommand.java': '''package api; class ShowNebulasCommand {
 @Override
 public void execute() { ctx.getGrantAuth(); }
 public void unrelatedCleanup() { ctx.getNoiseAuth(); }
}''',
                    'api/Context.java': '''package api; class Context {
 public GrantAuth getGrantAuth() { return null; }
 public NoiseAuth getNoiseAuth() { return null; }
}''',
                    'api/GrantAuth.java': 'package api; class GrantAuth {}',
                    'api/NoiseAuth.java': 'package api; class NoiseAuth {}',
                })
            records = report['budget']['business_navigation']['getter_companions']
            self.assertIn('api/GrantAuth.java', [r['path'] for r in records])
            self.assertNotIn('api/NoiseAuth.java', [r['path'] for r in records])
            self.assertEqual([], report['required_tests'])

    def test_declared_parent_then_written_receiver_is_bounded_two_hop_candidate(self):
        from tests import test_business_navigation as fixtures
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong',
                'SHOW NEBULAS;', {
                    'api/ShowNebulasCommand.java': 'package api; class ShowNebulasCommand extends ShowCommand {}',
                    'api/ShowCommand.java': '''package api; import service.Registry;
class ShowCommand { @Override
 public Object execute() { Registry store = factory(); return store.lookup(); }
}''',
                    'service/Registry.java': '''package service; import deep.Unsearched;
class Registry { public Object lookup() { Unsearched more = factory(); return more.leak(); } }''',
                    'deep/Unsearched.java': 'package deep; class Unsearched { public Object leak() { return null; } }',
                    'wrong/ShowCommand.java': 'package wrong; class ShowCommand {}',
                })
            paths = {row['path'] for row in report['files']}
            self.assertIn('api/ShowCommand.java', paths)
            self.assertIn('service/Registry.java', paths)
            self.assertNotIn('deep/Unsearched.java', paths)
            self.assertNotIn('wrong/ShowCommand.java', paths)
            budget = report['budget']['business_navigation']
            self.assertEqual(2, budget['companion_additional_depth'])
            self.assertEqual(2, budget['companion_depths']['service/Registry.java'])
            self.assertTrue(budget['declared_parent_companions'])
            self.assertTrue(all(not r['necessary_companion'] for r in budget['declared_parent_companions']))
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])

    def test_explicit_referenced_method_may_continue_but_overloads_stay_unknown(self):
        body = '''package service; import lib.Store;
class Registry extends BackgroundWorker {
 public Object lookup() { Store data = factory(); return data.read(); }
 @Override
 public Object unrelated() { Store data = factory(); return data.delete(); }
}'''
        evidence = entry_evidence(body, 'Registry', member_names=['lookup'], include_overrides=False)
        self.assertEqual(['read'], [r['member'] for r in evidence['receivers']])
        self.assertEqual([], evidence['parents'])
        overloaded = body.replace(' public Object unrelated()', ' public Object lookup(int ignored)')
        evidence = entry_evidence(overloaded, 'Registry', member_names=['lookup'], include_overrides=False)
        self.assertEqual([], evidence['receivers'])
        self.assertIn('overloaded_entry_member_not_resolved:lookup', evidence['gaps'])

    def test_same_package_candidates_never_guess_wildcard_or_default_package(self):
        body = 'class Child extends Parent {}'
        self.assertEqual([], entry_evidence(body, 'Child')['parents'])
        body = 'package api; import other.*; class Child extends Parent {}'
        self.assertEqual([], entry_evidence(body, 'Child')['parents'])
        body = 'package api; class Child extends Parent {}'
        self.assertEqual('api.Parent', entry_evidence(body, 'Child')['parents'][0]['target_qualified_name'])

    def test_companion_requires_java_and_exact_qualified_import_not_same_name(self):
        from tests import test_business_navigation as fixtures
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula objects leak',
                'SHOW NEBULAS;', {
                    'entry/ShowNebulasCommand.java': 'package entry; import lib.Registry;\nclass ShowNebulasCommand {\n @Override\n public Object execute() { Registry store = factory(); return store.lookup(); }\n}',
                    'lib/Registry.java': 'package lib; class Registry {\n public Object lookup() { return null; }\n}',
                    'wrong/Registry.java': 'package wrong; class Registry {\n public Object lookup() { return null; }\n}',
                    'native/Registry.h': 'class Registry {\n int lookup() { return 0; }\n};',
                })
            paths = {r['path'] for r in report['files']}
            self.assertIn('lib/Registry.java', paths)
            self.assertNotIn('wrong/Registry.java', paths)
            self.assertNotIn('native/Registry.h', paths)
            # The same qualified-name guard now rejects a known wrong file
            # from bound metadata before spending its body-read budget.
            entries = report['budget']['business_navigation']['entry_method_evidence']
            rejected = [r for entry in entries for r in entry.get('indexed_qualified_type_rejections', [])]
            self.assertIn('wrong/Registry.java', [r['path'] for r in rejected])
            self.assertTrue(all(r['body_read'] is False for r in rejected))
            self.assertFalse(report['allowed_files'])

    def test_override_body_uses_written_local_type_not_receiver_name(self):
        text = '''package api;
import lib.Registry;
class ShowObjects {
 @Override
 public Object execute(Context ctx) {
   Registry store = ctx.getStore();
   return store.lookup("name");
 }
 public Object unrelated() { Hidden store = hidden; return store.leak(); }
}'''
        value = entry_evidence(text, 'ShowObjects')
        self.assertEqual(['execute'], [r['symbol'] for r in value['methods']])
        self.assertEqual(['api.Context', 'lib.Registry'], [r['target_qualified_name'] for r in value['receivers']])
        self.assertFalse(value['receivers'][0]['necessary_companion'])
        self.assertFalse(value['receivers'][0]['dispatch_verified'])

    def test_shadowed_or_missing_import_is_not_resolved_and_strings_are_not_calls(self):
        text = '''import lib.Registry;
class ShowObjects {
 @Override
 public Object execute(Registry store) {
   Registry store = other;
   Missing unknown = other;
   String s = "store.fake()";
   unknown.find();
   return store.lookup();
 }
}'''
        value = entry_evidence(text, 'ShowObjects')
        self.assertEqual([], value['receivers'])
        self.assertIn('ambiguous_or_shadowed_receiver:store', value['gaps'])

    def test_unannotated_same_name_and_large_body_do_not_become_entry_proof(self):
        self.assertEqual([], entry_evidence('class C { public void execute() {} }', 'C')['methods'])
        value = entry_evidence('class C { @Override\n public void execute() {' + ' ' * 9000 + '} }', 'C')
        self.assertEqual([], value['methods'])
        self.assertIn('override_body_missing_or_exceeds_8192_chars', value['gaps'])
