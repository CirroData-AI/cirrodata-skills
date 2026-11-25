import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cirrodata_skills.source_context_selection import select_source_context
from cirrodata_skills.test_clue_selection import select_clues


def row(path, evidence='function_definition', *, status='inspected_lexically', kind='source', operation=None):
    return {'path': path, 'blob_id': 'a' * 40, 'kind': kind, 'inspection_status': status,
            'operation_evidence': operation or {},
            'symbol_evidence': [{'kind': evidence, 'term': 'target'}] if evidence else []}


class SourceContextSelectionTest(unittest.TestCase):
    def test_pure_references_remain_auditable_without_filling_display(self):
        definition = row('src/Engine.cpp')
        references = [row('src/' + name + '.cpp', kind) for name, kind in
                      [('Caller', 'code_reference'), ('Import', 'dependency_reference'),
                       ('Message', 'string_reference'), ('Comment', 'comment_reference')]]
        test = row('tests/EngineTest.cpp', 'assertion_reference', kind='test')
        selected, audit = select_source_context([definition, *references, test])
        self.assertEqual([definition, test], selected)
        self.assertEqual([r['path'] for r in references], [r['path'] for r in audit['deferred']])
        self.assertTrue(all(r['semantic_relevance'] == 'unreviewed' for r in audit['deferred']))
        self.assertFalse(audit['unrelated_labels_created'] or audit['automatic_mutation_authorized'])

    def test_reference_only_fallback_preserves_available_caller_evidence(self):
        sources = [row('src/Caller.cpp', 'code_reference'), row('src/Message.cpp', 'string_reference')]
        selected, audit = select_source_context(sources)
        self.assertEqual(sources, selected)
        self.assertTrue(audit['fallback_no_inspected_declaration'])
        self.assertEqual([], audit['deferred'])

    def test_bound_unread_declarations_and_named_callable_survive(self):
        sources = [row('src/Root.java'),
                   row('src/Large.java', None, status='deferred_budget',
                       operation={'indexed_declarations': [{'symbol': 'target'}]}),
                   row('src/Type.java', None, status='deferred_budget', operation={'indexed_type': 'Target'}),
                   row('src/Large.h', None, status='deferred_budget'),
                   row('src/Unbound.java', None, status='deferred_budget')]
        selected, audit = select_source_context(sources, callable_paths={'src/Large.h'})
        self.assertEqual(sources[:4], selected)
        self.assertEqual('src/Unbound.java', audit['deferred'][0]['path'])
        self.assertEqual('deferred_budget', selected[1]['inspection_status'])

    def test_unread_metadata_alone_does_not_suppress_the_only_read_caller(self):
        sources = [row('src/Large.h', None, status='deferred_budget'), row('src/Caller.cpp', 'code_reference')]
        self.assertEqual(sources, select_source_context(sources, callable_paths={'src/Large.h'})[0])

    def test_no_backfill_after_capping_and_tests_remain_unchanged(self):
        sources = [row('src/Root.cpp'), row('src/Caller.cpp', 'code_reference'), row('src/Other.cpp')]
        capped, _ = select_clues(sources, 2)
        selected, audit = select_source_context(capped)
        self.assertEqual([sources[0]], selected)
        self.assertNotIn(sources[2], selected)
        self.assertFalse(audit['backfilled'])

    def test_declared_types_and_forward_declarations_are_not_just_references(self):
        sources = [row('src/Type.java', 'type_definition'), row('src/Type.h', 'type_declaration')]
        self.assertEqual(sources, select_source_context(sources)[0])

    def test_bound_behavior_entry_survives_lexical_definition_scan_limits(self):
        sources = [row('shared/Guard.java', 'type_definition'), row('api/Endpoint.java', 'code_reference')]
        self.assertEqual(sources, select_source_context(sources, behavior_anchor_paths={'api/Endpoint.java'})[0])
        # An unobserved, unbound reference does not receive this protection.
        self.assertEqual([sources[0]], select_source_context(sources)[0])

    def test_deferring_a_read_reference_does_not_erase_its_io_cost_or_trace(self):
        from tests import test_localization_investigation as fixtures
        from cirrodata_skills import localization_investigation as engine
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo = fixtures.LocalizationInvestigationTest().fixture(Path(directory), 'target_symbol fails', {
                'src/Own.cpp': 'int target_symbol(int x) { return x; }\n',
                'src/Caller.cpp': 'int invoke(int x) { return target_symbol(x); }\n',
                'test/OwnTest.cpp': 'assert(target_symbol(1) == 1);\n'})
            reads = []
            original = engine.git_output
            def record(repo, *args, **kwargs):
                data = original(repo, *args, **kwargs)
                if args[:2] == ('cat-file', 'blob'):
                    reads.append(len(data))
                return data
            with patch.object(engine, 'git_output', side_effect=record):
                report = engine.investigate_run(workspace, 'test-run')
        self.assertNotIn('src/Caller.cpp', [r['path'] for r in report['files']])
        audit = report['budget']['source_context_selection']
        self.assertIn('src/Caller.cpp', [r['path'] for r in audit['deferred']])
        caller = next(r for r in audit['deferred'] if r['path'] == 'src/Caller.cpp')
        self.assertEqual(len('int invoke(int x) { return target_symbol(x); }\n'.encode()),
                         caller['already_accounted_read_bytes'])
        self.assertEqual(caller['already_accounted_read_bytes'], audit['deferred_already_accounted_bytes'])
        self.assertEqual(sum(reads), report['budget']['inspected_bytes'])
        self.assertEqual(len(reads), report['budget']['inspected_files'])
        self.assertTrue(audit['all_physical_read_costs_retained'])
        self.assertFalse(report['automatic_mutation_authorized'])
