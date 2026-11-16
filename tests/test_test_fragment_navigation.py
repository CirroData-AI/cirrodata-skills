import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from cirrodata_skills.fragment_requests import MATCH_VERSION, match_offset, validate_request
from cirrodata_skills.investigation_cycle import append_action, action_status
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_session import inspect_next, fragment_status
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from cirrodata_skills.test_fragment_navigation import deferred_test_requests, request
from tests import test_business_navigation as fixtures


class TestFragmentNavigationTest(unittest.TestCase):
    def test_locator_includes_sql_strings_excludes_comments_and_preserves_utf8_offsets(self):
        raw = '// mystery(0) 中文\ncheck("select mystery(1)")\ncheck("select mystery(2)")\n'.encode()
        item = request('x.groovy', 'a' * 40, 'mystery')['fragments'][0]
        self.assertEqual(raw.index(b'check'), match_offset(raw, item))
        item['occurrence'] = 2
        self.assertEqual(raw.rfind(b'check'), match_offset(raw, item))
        for changed in ({**item, 'occurrence': 3}, {**item, 'length': 2}):
            with self.assertRaises(QualificationError):
                match_offset(raw, changed)
        value = request('x.groovy', 'a' * 40, 'mystery')
        validate_request(value)
        for key, bad in [('blob_id', 'x'), ('occurrence', True), ('occurrence', 65),
                         ('match_term', 'unlisted'), ('path', '../outside')]:
            changed = copy.deepcopy(value); changed['fragments'][0][key] = bad
            with self.assertRaises(QualificationError):
                validate_request(changed)
        value['fragments'][0]['offset'] = 0
        with self.assertRaises(QualificationError):
            validate_request(value)

    def test_deferred_metadata_never_reads_body_or_invents_nonmatching_test(self):
        calls = []
        rows, stats = deferred_test_requests(['x.groovy', 'y.groovy', 'z.cpp'],
            {'x.groovy': {'mystery'}, 'y.groovy': {'other'}, 'z.cpp': {'mystery'}}, ['mystery'],
            lambda p: calls.append(p) or 'a' * 40, budget=1)
        self.assertEqual(['x.groovy'], calls)
        self.assertEqual(0, stats['body_bytes_read'])
        self.assertFalse(rows[0]['deferred_test']['body_inspected'])
        self.assertEqual(MATCH_VERSION, rows[0]['request']['schema_version'])
        self.assertEqual([], deferred_test_requests(['x.groovy'], {'x.groovy': {'mystery'}},
            ['mystery'], lambda p: self.fail('lookup over zero budget'), budget=0)[0])

    def fixture(self, directory):
        path = 'regression-test/suites/x/large_cases.groovy'
        source = ('def check_query = { String statement ->\n'
                  ' def actual = sql(statement)\n assertEquals(expected, actual)\n}\n'
                  + '// padding\n' * 8500 + 'check_query("select mystery(1)")\n')
        report = fixtures.BusinessNavigationTest().report(directory, 'Wrong function result', 'select mystery(1);', {
            'src/value.cpp': 'constexpr auto name = "mystery";\nint mystery(int x) { return x; }', path: source})
        workspace = Path(directory) / 'workspace'; origin = workspace / 'inputs/business/source.json'
        origin.write_text(json.dumps(report))
        return workspace, origin, report, path, source

    def resolve(self, workspace, origin, q, parent=None):
        selected = prepare_proposal(workspace, 'business', origin, sha256_file(origin), q['id'])
        awaiting = append_action(workspace, 'business', Path(selected['action_request']), parent_sha256=parent)
        current = fragment_status(workspace, 'business')
        read = inspect_next(workspace, 'business', Path(selected['fragment_request']), parent_sha256=current['parent_sha256'])
        response = origin.parent / ('assessment-' + q['id'] + '.json')
        response.write_text(json.dumps({'outcome': 'inconclusive',
            'observation': 'Written text only; receiver, comparator and coverage remain unverified.',
            'fragment_report_sha256': read['sha256']}))
        assessed = append_action(workspace, 'business', response, parent_sha256=awaiting['sha256'])
        return read, assessed, selected

    def test_large_test_to_helper_uses_one_blob_cache_and_verified_action_chain(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, origin, report, path, source = self.fixture(directory)
            self.assertNotIn(path, [f['path'] for f in report['files']])
            q = next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['path'] == path)
            first, assessed, _ = self.resolve(workspace, origin, q)
            self.assertEqual(len(source.encode()), first['report']['round_read_bytes'])
            self.assertLessEqual(len(first['report']['fragments'][0]['text'].encode()), 16384)
            before = {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
            feedback = hypothesis_feedback(workspace, 'business', origin, sha256_file(origin))
            self.assertTrue(feedback['written_test_reviews'])
            helper = next(q for q in feedback['continuation_proposals'] if q['question_kind'] == 'inspect_fragment_test_helper')
            self.assertEqual(before, {str(p): sha256_file(p) for p in workspace.rglob('*') if p.is_file()})
            second, _, selected = self.resolve(workspace, origin, helper, assessed['sha256'])
            self.assertEqual(0, second['report']['round_read_bytes'])
            self.assertEqual(len(source.encode()), second['report']['cache_read_bytes'])
            feedback = hypothesis_feedback(workspace, 'business', origin, sha256_file(origin))
            review = feedback['written_helper_reviews'][0]
            self.assertEqual('statement', review['invocation_mapping_candidates'][0]['candidate_parameter'])
            self.assertEqual('sql', review['body_evidence']['calls'][0]['symbol'])
            self.assertEqual('not_verified', review['receiver_binding'])
            self.assertFalse(review['required_test_authority'] or review['golden_binding'])
            self.assertFalse(feedback['continuation_proposals'])
            third = inspect_next(workspace, 'business', Path(selected['fragment_request']), parent_sha256=second['sha256'])
            self.assertTrue(third['report']['fragments'][0]['reused'])
            self.assertEqual(0, third['report']['round_read_bytes'])
            self.assertEqual(len(source.encode()), third['report']['cache_read_bytes'])
            status = action_status(workspace, 'business')
            self.assertEqual(4, status['records'])
            self.assertEqual(3, status['fragment_resume']['completed_rounds'])
            self.assertEqual(len(source.encode()) * 2, status['fragment_resume']['charged_cache_read_bytes'])
            self.assertFalse(status['allowed_files'] or third['report']['required_tests'])

    def test_wrong_blob_reads_nothing_missing_match_is_charged_without_report(self):
        for wrong_blob in (True, False):
            with self.subTest(wrong_blob=wrong_blob), tempfile.TemporaryDirectory() as directory:
                workspace, origin, report, path, source = self.fixture(directory)
                q = next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['path'] == path)
                value = copy.deepcopy(q['fragment_request'])
                if wrong_blob: value['fragments'][0]['blob_id'] = '0' * 40
                else: value['fragments'][0]['occurrence'] = 64
                p = origin.parent / 'bad.json'; p.write_text(json.dumps(value))
                with self.assertRaises(QualificationError): inspect_next(workspace, 'business', p)
                state = fragment_status(workspace, 'business')
                self.assertEqual(0 if wrong_blob else len(source.encode()), state['charged_read_bytes'])
                self.assertEqual(0, state['completed_rounds'])
