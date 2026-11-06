import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.investigation_relations import comparison_links
from cirrodata_skills.relation_index import extract_anchors, resolve_anchors, query_relations
from scripts.build_repo_index import build_index
from tests import test_localization_investigation as fixtures


def blob(text):
    raw = text.encode()
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


SOURCES = {
    'api/Web.java': 'package api; import service.Reader; class Web { private Reader reader; '
        '@GetMapping("/api/read") public Object show() { return this.reader.read(); } }',
    'service/Reader.java': 'package service; import infra.Settings; import backend.Store; '
        'public class Reader { private Store store; public Object read() { '
        'if (Settings.allow_read) { return this.store.fetch(); } return null; } '
        'public Object unused() { return this.store.erase(); } }',
    'infra/Settings.java': 'package infra; public class Settings { public static boolean allow_read=true; }',
    'backend/Store.java': 'package backend; public class Store { public Object fetch() { return null; } '
        'public Object erase() { return null; } }',
}


class JavaDutyNavigationTest(unittest.TestCase):
    def resolve(self, sources):
        records = [r for p, t in sources.items() for r in extract_anchors(p, t, blob(t), complete=True)]
        reads = []
        stats = {}
        records = resolve_anchors(records, source_reader=lambda p, remaining: reads.append(p) or sources.get(p),
                                  navigation_stats=stats)
        return records, reads, stats

    def test_handler_exact_method_guard_and_delegate_are_bound_without_recursion_or_runtime_claim(self):
        records, reads, stats = self.resolve(SOURCES)
        guard = next(r for r in records if r['kind'] == 'java_method_guard_reference')
        delegate = next(r for r in records if r['kind'] == 'java_method_delegation')
        self.assertEqual('read', guard['symbol'])
        self.assertEqual('Settings.allow_read', guard['guard_expression'])
        self.assertEqual('not_evaluated', guard['configuration_status'])
        self.assertEqual(['infra/Settings.java'], [t['path'] for t in guard['targets']])
        self.assertEqual(['fetch'], [t['symbol'] for t in delegate['targets']])
        self.assertNotIn('erase', [r['referenced_member'] for r in records if r['kind'] == 'java_method_delegation'])
        self.assertEqual(1, reads.count('service/Reader.java'))
        self.assertEqual(2, stats['http_body_continuations'])
        self.assertTrue(all(r['body_continuation_depth'] == 1 for r in (guard, delegate)))
        links = comparison_links(records)
        self.assertTrue(any(c['edges'][0]['kind'] == 'http_member_delegation' and
                            c['edges'][1]['kind'] == 'java_method_delegation' for c in links['chains']))
        self.assertTrue(all(not c['root_cause_confirmed'] for c in links['chains']))

    def test_overloads_are_preserved_and_shadowed_missing_or_commented_receivers_do_not_resolve(self):
        sources = dict(SOURCES)
        sources['backend/Store.java'] = sources['backend/Store.java'].replace('fetch()', 'fetch(int n)')[:-1] + \
            ' public Object fetch(String n) { return null; } }'
        records, _, _ = self.resolve(sources)
        self.assertEqual(2, len(next(r for r in records if r['kind'] == 'java_method_delegation')['targets']))
        for replacement in ('import backend.Store;', 'private Store store;'):
            sources = {**SOURCES, 'service/Reader.java': SOURCES['service/Reader.java'].replace(replacement, '')}
            records, _, _ = self.resolve(sources)
            self.assertEqual([], next(r for r in records if r['kind'] == 'java_method_delegation')['targets'])
        sources = {**SOURCES, 'service/Reader.java': SOURCES['service/Reader.java'].replace(
            'read()', 'read(Store store)').replace('this.store.fetch()', 'store.fetch()')}
        records, _, _ = self.resolve(sources)
        self.assertEqual('shadowed_receiver', next(r for r in records if r['kind'] == 'java_method_delegation')['target_gap'])
        sources = {**SOURCES, 'service/Reader.java': 'package service; public class Reader { '
            'public Object read() { /* return this.store.fetch(); */ return null; } }'}
        records, _, _ = self.resolve(sources)
        self.assertFalse(any(r['kind'].startswith('java_method_') for r in records))

    def test_real_index_query_follows_exact_anchor_and_keeps_all_permissions_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace, repo = fixtures.LocalizationInvestigationTest().fixture(root, 'GET /api/read gives wrong data', SOURCES)
            index = root / 'index'
            summary = build_index(repo, index, 512, False, [], True)
            records, binding = query_relations(repo, index, summary['repository_binding']['head_sha'], ['/api/read'])
            self.assertTrue(any(r['kind'] == 'java_method_delegation' and r['targets'] for r in records))
            self.assertEqual(1, binding['navigation_expansion']['additional_depth'])
            self.assertFalse(binding['navigation_expansion']['automatic_selection'])
            from cirrodata_skills.localization_investigation import investigate_run
            report = investigate_run(workspace, 'test-run', relation_index=index)
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])
            self.assertFalse(report['automatic_mutation_authorized'])

    def test_reference_fanout_is_bounded_and_truncation_is_visible(self):
        body = ' '.join('if (Settings.allow_read) {}' for _ in range(20))
        sources = {**SOURCES, 'service/Reader.java': 'package service; import infra.Settings; '
            'public class Reader { public Object read() { ' + body + ' return null; } }'}
        records, _, stats = self.resolve(sources)
        self.assertEqual(8, len([r for r in records if r['kind'] == 'java_method_guard_reference']))
        self.assertTrue(stats['http_body_continuations_truncated'])
        self.assertLessEqual(stats['target_source_bytes'], stats['target_source_byte_limit'])

    def test_handler_assignment_and_standalone_calls_keep_business_delegation_not_only_return_wrapper(self):
        sources = {**SOURCES, 'api/Web.java': 'package api; import service.Reader; class Web { '
            'private Reader reader; @GetMapping("/api/read") public Object show() { '
            'Object value = this.reader.read(); return value; } }'}
        records, _, _ = self.resolve(sources)
        self.assertTrue(any(r['kind'] == 'http_member_delegation' and r['referenced_member'] == 'read'
                            and r['targets'] for r in records))
        self.assertTrue(any(r['kind'] == 'java_method_guard_reference' and r['targets'] for r in records))


if __name__ == '__main__':
    unittest.main()
