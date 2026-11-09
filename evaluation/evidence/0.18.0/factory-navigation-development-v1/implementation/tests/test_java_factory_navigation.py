import tempfile
import unittest

from cirrodata_skills.java_entry_navigation import entry_evidence
from cirrodata_skills.java_factory_navigation import fluent_member
from tests import test_business_navigation as fixtures


class JavaFactoryNavigationTest(unittest.TestCase):
    def test_only_flat_written_one_hop_is_recorded_not_nested_receiver_solving(self):
        text = '''package api; import lib.Factory;
class Entry { @Override
 public void run(Factory factory) {
   factory.open().check(); factory.open().list();
   factory.other(nested()).bad(); String s = "factory.open().fake()";
 }
}'''
        value = entry_evidence(text, 'Entry')
        row = next(r for r in value['receivers'] if r['member'] == 'open')
        self.assertEqual({'open': ['check', 'list']}, row['returned_member_requests'])
        other = next(r for r in value['receivers'] if r['member'] == 'other')
        self.assertEqual({}, other['returned_member_requests'])
        self.assertIsNone(fluent_member('nested()).bad()', 0))

    def test_explicit_unique_factory_return_retains_next_member_not_constructor_only(self):
        text = '''package api; import service.Checker;
class Factory {
 public Checker open() { return new Checker(); }
 public Checker unrelated() { return null; }
}'''
        value = entry_evidence(text, 'Factory', member_names=['open'], include_overrides=False,
            returned_member_requests={'open': ['check']})
        returned = [r for r in value['receivers'] if r['receiver_binding'] == 'written_factory_declared_return_not_runtime_type']
        self.assertEqual(['service.Checker'], [r['target_qualified_name'] for r in returned])
        self.assertEqual(['check'], [r['member'] for r in returned])
        self.assertTrue(all(not r['dispatch_verified'] and not r['necessary_companion'] for r in returned))

    def test_missing_import_overload_generic_and_unread_factories_remain_unknown(self):
        bodies = (
            'package api; class Factory { public Checker open() { return null; } }',
            'package api; import service.Checker; class Factory { public Checker open() { return null; } public Checker open(int n) { return null; } }',
            'package api; import service.Checker; class Factory<Checker> { public Checker open() { return null; } }',
            'package api; import service.Checker; class Factory { public <Checker> Checker open() { return null; } }',
            'package api; import service.Checker; class Factory { public java.util.List<Checker> open() { return null; } }',
        )
        for text in bodies:
            with self.subTest(text=text):
                value = entry_evidence(text, 'Factory', member_names=['open'], include_overrides=False,
                    returned_member_requests={'open': ['check']})
                self.assertFalse(any(r['receiver_binding'] == 'written_factory_declared_return_not_runtime_type' for r in value['receivers']))
                self.assertTrue(value['gaps'])
        value = entry_evidence(bodies[0], 'Factory', include_overrides=False, returned_member_requests={'open': ['check']})
        self.assertIn('factory_member_missing_overloaded_or_unread:open', value['gaps'])

    def test_explicit_description_focus_reads_only_identifier_matching_override(self):
        text = '''package api; import service.Store;
class AnalyzeQZX {
 @Override
 public void build() { QZXPlan plan = null; Store store = null; store.check(plan); }
 @Override
 public void close() { Store store = null; store.delete(); String s = "QZXPlan"; }
}'''
        value = entry_evidence(text, 'AnalyzeQZX', override_focus_terms=['qzx'])
        self.assertEqual(['build'], [m['symbol'] for m in value['methods']])
        self.assertEqual(['check'], [r['member'] for r in value['receivers']])
        self.assertIn('override_body_has_no_explicit_focus:close', value['gaps'])
        with self.assertRaises(ValueError):
            entry_evidence(text, 'AnalyzeQZX', override_focus_terms=['x'] * 5)

    def test_exact_factory_return_and_following_member_reach_existing_two_hop_inspection(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility leaks', 'SHOW NEBULAS;', {
                'api/ShowNebulasCommand.java': '''package api; import lib.Factory;
class ShowNebulasCommand { @Override
 public void run(Factory factory) { factory.open().check(); }
}''',
                'lib/Factory.java': '''package lib; import service.Checker;
class Factory { public Checker open() { return new Checker(); } }''',
                'service/Checker.java': '''package service; import deep.Unsearched;
class Checker { public void check() { new Unsearched(); } }''',
                'deep/Unsearched.java': 'package deep; class Unsearched {}',
            })
            records = report['budget']['business_navigation']['written_receiver_companions']
            checker = next(row for row in records if row['path'] == 'service/Checker.java')
            self.assertIn('check', checker['referenced_members'])
            self.assertEqual(2, report['budget']['business_navigation']['companion_depths']['service/Checker.java'])
            self.assertNotIn('deep/Unsearched.java', [row['path'] for row in report['files']])
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])

    def test_unmapped_explicit_acronym_can_seed_body_matching_entry_not_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'QZX query bypasses validation', 'SELECT x FROM t;', {
                'api/AnalyzeQZX.java': '''package api; import service.Store;
class AnalyzeQZX { @Override
 public void build() { QZXPlan plan = null; Store store = null; store.check(plan); }
 @Override
 public void close() { Store store = null; store.delete(); }
}''',
                'service/Store.java': 'package service; class Store { public void check(Object plan) {} public void delete() {} }',
            })
            entries = report['budget']['business_navigation']['entry_method_evidence']
            entry = next(row for row in entries if row['path'] == 'api/AnalyzeQZX.java')
            self.assertEqual(['build'], [row['symbol'] for row in entry['methods']])
            self.assertIn('explicit_description_type', entry['entry_seed_basis'])
            target = next(row for row in report['budget']['business_navigation']['written_receiver_companions'] if row['path'] == 'service/Store.java')
            self.assertEqual(['check'], target['referenced_members'])
            self.assertEqual([], report['allowed_files'])
