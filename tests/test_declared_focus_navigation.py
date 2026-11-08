import tempfile
import unittest

from cirrodata_skills.declared_focus_navigation import discover_types
from tests import test_business_navigation as navigation_fixtures


def row(name, path=None):
    return {'name': name, 'path': path or 'src/' + name + '.java', 'kind': 'class', 'line': 1}


def features(terms, *, heads=None, calls=None, operations=None, hints=None):
    return {'focus_terms': terms.split(), 'statement_heads': heads or [],
            'function_calls': calls or [], 'operations': operations or [], 'description_name_hints': hints or []}


class DeclaredFocusNavigationTest(unittest.TestCase):
    def test_unknown_object_uses_declared_compounds_not_fixed_paths(self):
        rows = [row('ShowNebulasCommand'), row('ExplainNebulaCommand'), row('NebulaStorage'),
                row('HashDistributionInfo'), row('NebulaTest'), row('NebulaFake', 'tests/NebulaFake.java')]
        result, stats = discover_types(rows, features('nebula object leaks', heads=[['show', 'nebulas'], ['explain', 'nebula']]))
        self.assertIn('src/ShowNebulasCommand.java', result)
        self.assertNotIn('src/NebulaStorage.java', result)
        self.assertIn('src/ExplainNebulaCommand.java', result)
        self.assertNotIn('src/HashDistributionInfo.java', result)
        self.assertNotIn('src/NebulaTest.java', result)
        self.assertNotIn('tests/NebulaFake.java', result)
        self.assertFalse(stats['ownership_verified'])
        self.assertEqual(0, stats['source_bytes_read'])

    def test_common_prose_substrings_and_undeclared_names_do_not_route(self):
        rows = [row('OtherObject'), row('SomewhereHandler')]
        result, _ = discover_types(rows, features('where same only nebulous'))
        self.assertEqual({}, result)
        rows = [row('CommonThing' + str(i)) for i in range(49)]
        result, stats = discover_types(rows, features('common', hints=['Common']))
        self.assertEqual({}, result)
        self.assertEqual([], stats['terms'])

    def test_named_call_or_existing_focused_operation_preserves_existing_path(self):
        rows = [row('NebulaController')]
        for value in (features('nebula', calls=['explicit_function']),
                      features('nebula', operations=[{'description_focus_match': True}])):
            result, stats = discover_types(rows, value)
            self.assertEqual({}, result)
            self.assertEqual('not_needed_named_call_or_focused_operation', stats['status'])

    def test_candidate_term_and_frequency_bounds_and_ambiguity_are_visible(self):
        rows = [row('NebulaController', 'package' + str(i) + '/NebulaController.java') for i in range(12)]
        result, stats = discover_types(rows, features('nebula', hints=['Nebula']))
        self.assertEqual(8, len(result))
        self.assertTrue(stats['candidates_truncated'])
        self.assertEqual(12, stats['terms'][0]['declared_file_frequency'])
        for bad in (0, 9):
            with self.assertRaises(ValueError):
                discover_types(rows, features('nebula'), limit=bad)

    def test_rare_prose_is_not_an_entity_and_entities_cannot_starve_each_other(self):
        rows = [row('LeakCheck'), row('LevelDecoder'), row('PersistInfo')]
        self.assertEqual({}, discover_types(rows, features('leak level persist'))[0])
        rows = [row('QuasarHandler' + str(i)) for i in range(12)] + [row('VEGAController')]
        result, stats = discover_types(rows, features('quasar vega', hints=['Quasar', 'VEGA']))
        self.assertIn('src/VEGAController.java', result)
        self.assertEqual(8, len(result))
        self.assertEqual('declared_entity_round_robin_not_semantic_resolution', stats['sampling'])

    def test_compounds_require_all_parts_and_observed_route_keeps_its_own_navigation(self):
        rows = [row('LevelDecoder'), row('RangerDorisController'), row('RangerHiveController'),
                row('CreateMaterializedViewInfo'), row('CreateViewInfo')]
        result, _ = discover_types(rows, features('column level ranger doris create view',
            hints=['column-level', 'ranger-doris'], heads=[['create', 'view']]))
        self.assertIn('src/RangerDorisController.java', result)
        self.assertIn('src/CreateViewInfo.java', result)
        self.assertNotIn('src/LevelDecoder.java', result)
        self.assertNotIn('src/RangerHiveController.java', result)
        self.assertNotIn('src/CreateMaterializedViewInfo.java', result)
        value = features('ranger doris', hints=['ranger-doris'])
        value['observed_route'] = True
        self.assertEqual({}, discover_types(rows, value)[0])
        value['observed_route'] = False
        value['direct_terms'] = ['reserve_replica']
        self.assertEqual({}, discover_types(rows, value)[0])

    def test_unknown_description_displaces_setup_but_never_authorizes_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            report = navigation_fixtures.BusinessNavigationTest().report(directory, 'Nebula objects leak information',
                'CREATE TABLE t(k INT) DISTRIBUTED BY HASH(k); SHOW NEBULAS;', {
                    'setup/DistributionInfo.java': 'class DistributionInfo {\n public void checkDistributionColumn() {}\n}',
                    'entry/ShowNebulasCommand.java': 'class ShowNebulasCommand {\n public void execute() {}\n}',
                    'store/NebulaStore.java': 'class NebulaStore {\n public void save() {}\n}',
                })
            paths = [r['path'] for r in report['files']]
            self.assertIn('entry/ShowNebulasCommand.java', paths)
            self.assertLess(paths.index('entry/ShowNebulasCommand.java'), paths.index('setup/DistributionInfo.java'))
            budget = report['budget']['business_navigation']
            self.assertEqual(['distribution_definition'], budget['unfocused_create_operations_demoted_not_excluded'])
            self.assertFalse(report['allowed_files'])
            self.assertFalse(report['required_tests'])
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)
            self.assertTrue(all(not r['editable'] for r in report['files']))
