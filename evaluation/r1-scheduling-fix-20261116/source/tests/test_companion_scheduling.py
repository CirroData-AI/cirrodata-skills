"""Scheduling must preserve stronger written dependencies under the byte cap."""
import tempfile
import unittest

from tests import test_business_navigation as fixtures


def padded(text, size):
    return text + '\n/*' + ' ' * (size - len(text.encode()) - 5) + '*/'


class CompanionSchedulingTest(unittest.TestCase):
    def test_same_member_merge_preserves_written_receiver_evidence(self):
        from cirrodata_skills.java_entry_navigation import entry_evidence
        from cirrodata_skills.business_navigation import BusinessSymbols
        from types import SimpleNamespace
        text = '''package api;
import engine.Store;
class ShowNebulasCommand { @Override public void run(Store store) {
 Store.lookup(); store.lookup(); Store.prepare();
} }'''
        evidence = entry_evidence(text, 'ShowNebulasCommand')
        lookup = next(r for r in evidence['receivers'] if r['member'] == 'lookup')
        self.assertEqual(['explicit_imported_type', 'written_declaration'], lookup['receiver_binding_evidence'])
        symbols = SimpleNamespace(classes={'Store': [{'path': 'engine/Store.java', 'line': 1,
            'language': 'java'}]}, declared_functions={})
        _, records, _ = BusinessSymbols.entry_companions(symbols, text, 'api/ShowNebulasCommand.java',
            {'operation_id': 'unmapped_description_declared_type', 'indexed_type': 'ShowNebulasCommand',
             'statement_name_compounds': [['show', 'nebulas']]})
        self.assertEqual(['lookup', 'prepare'], records[0]['referenced_members'])
        self.assertIn('written_declaration', records[0]['receiver_binding_evidence'])

    def test_imported_type_hints_do_not_starve_written_receiver_chain(self):
        sources = {
            'api/ShowNebulasCommand.java': '''package api;
import aux.HelperA;
import aux.HelperB;
import aux.HelperC;
import engine.Store;
class ShowNebulasCommand { @Override
 public void run(Store store) {
  HelperA.prepare(); HelperB.prepare(); HelperC.prepare(); store.lookup();
 }
}''',
            'engine/Store.java': padded('''package engine;
import engine.Resolver;
class Store { public void lookup() {
 Resolver resolver = new Resolver(); resolver.resolve();
} }''', 60000),
            'engine/Resolver.java': padded('''package engine;
class Resolver { public void resolve() {} }''', 60000),
        }
        sources.update({f'aux/Helper{n}.java': padded(
            f'package aux; class Helper{n} {{ public static void prepare() {{}} }}', 56000)
            for n in 'ABC'})
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong',
                'SHOW NEBULAS;', sources)
        read = [r['path'] for r in report['files'] if r['inspection_status'] == 'inspected_lexically']
        self.assertIn('engine/Store.java', read)
        self.assertIn('engine/Resolver.java', read)
        for helper in ('aux/HelperA.java', 'aux/HelperB.java', 'aux/HelperC.java'):
            if helper in read:
                self.assertLess(read.index('engine/Resolver.java'), read.index(helper))
        hints = [r for r in report['files'] if r['path'].startswith('aux/')]
        self.assertTrue(hints)
        self.assertTrue(all(r['operation_evidence']['companion_schedule_priority'] == 1 for r in hints))
        resolver = next(r for r in report['files'] if r['path'] == 'engine/Resolver.java')
        self.assertEqual(0, resolver['operation_evidence']['companion_schedule_priority'])
        self.assertTrue(any(p.startswith('aux/') for p in read))
        self.assertLessEqual(report['budget']['inspected_bytes'], 262144)
        self.assertEqual(65536, report['budget']['max_blob_bytes'])
        self.assertEqual(262144, report['budget']['max_source_bytes'])
        self.assertEqual([], report['allowed_files'])
        self.assertEqual([], report['required_tests'])

    def test_only_imported_type_hint_still_gets_body_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            report = fixtures.BusinessNavigationTest().report(directory, 'Nebula visibility is wrong',
                'SHOW NEBULAS;', {
                    'api/ShowNebulasCommand.java': '''package api;
import engine.Store;
class ShowNebulasCommand { @Override public void run() { Store.lookup(); } }''',
                    'engine/Store.java': 'package engine; class Store { public static void lookup() {} }',
                })
        self.assertIn('engine/Store.java', [r['path'] for r in report['files']
            if r['inspection_status'] == 'inspected_lexically'])
        records = report['budget']['business_navigation']['written_receiver_companions']
        self.assertTrue(any(r['path'] == 'engine/Store.java'
            and r.get('target_type_status') == 'exact_qualified_type_present' for r in records))
        self.assertFalse(report['automatic_mutation_authorized'])
