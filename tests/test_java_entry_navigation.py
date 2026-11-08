import unittest
import tempfile

from cirrodata_skills.java_entry_navigation import entry_evidence


class JavaEntryNavigationTest(unittest.TestCase):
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
            self.assertTrue(report['budget']['business_navigation']['entry_type_mismatches'])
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
        self.assertEqual(['lib.Registry'], [r['target_qualified_name'] for r in value['receivers']])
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
