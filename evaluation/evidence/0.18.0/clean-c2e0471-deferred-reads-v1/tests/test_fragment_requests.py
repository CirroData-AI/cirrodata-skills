import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from cirrodata_skills.fragment_requests import LINE_VERSION, validate_request, line_offset
from cirrodata_skills.investigation_session import inspect_next, fragment_status
from cirrodata_skills.qualification import QualificationError
from tests import test_investigation_session as sessions


class LineFragmentRequestTest(unittest.TestCase):
    def request(self, repo, path='src/Large.cpp', line=10001, symbol='target_func'):
        blob = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD:' + path]).decode().strip()
        return {'schema_version': LINE_VERSION, 'fragments': [
            {'path': path, 'line_start': line, 'anchor_symbol': symbol, 'blob_id': blob,
             'length': 200, 'terms': [symbol]}]}

    def test_large_line_anchor_charges_full_blob_and_repeat_cache_read(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo, request = sessions.FragmentSessionTest().fixture(directory)
            request.write_text(json.dumps(self.request(repo)))
            first = inspect_next(workspace, 'test-run', request)
            raw = Path(first['report_path']).read_bytes()
            self.assertGreater(first['report']['round_read_bytes'], 65536)
            self.assertEqual(10001, first['report']['fragments'][0]['line_start'])
            self.assertIn('target_func', first['report']['fragments'][0]['text'])
            second = inspect_next(workspace, 'test-run', request, parent_sha256=first['sha256'])
            self.assertEqual(0, second['report']['round_read_bytes'])
            self.assertEqual(first['report']['round_read_bytes'], second['report']['cache_read_bytes'])
            self.assertTrue(second['report']['fragments'][0]['reused'])
            self.assertEqual(raw, Path(first['report_path']).read_bytes())
            self.assertFalse(second['report']['automatic_mutation_authorized'])

    def test_wrong_blob_is_rejected_before_source_read(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo, request = sessions.FragmentSessionTest().fixture(directory)
            data = self.request(repo)
            data['fragments'][0]['blob_id'] = '0' * 40
            request.write_text(json.dumps(data))
            with self.assertRaisesRegex(QualificationError, 'tree/blob mismatch'):
                inspect_next(workspace, 'test-run', request)
            self.assertEqual(0, fragment_status(workspace, 'test-run')['charged_read_bytes'])

    def test_missing_line_or_comment_anchor_consumes_read_but_appends_nothing(self):
        for line, symbol in ((999999, 'target_func'), (1, 'filler')):
            with self.subTest(line=line), tempfile.TemporaryDirectory() as directory:
                workspace, repo, request = sessions.FragmentSessionTest().fixture(directory)
                request.write_text(json.dumps(self.request(repo, line=line, symbol=symbol)))
                with self.assertRaises(QualificationError):
                    inspect_next(workspace, 'test-run', request)
                state = fragment_status(workspace, 'test-run')
                self.assertGreater(state['charged_read_bytes'], 65536)
                self.assertEqual(0, state['completed_rounds'])

    def test_version_keys_and_boolean_ranges_fail_closed(self):
        value = {'schema_version': LINE_VERSION, 'fragments': [{'path': 'x.cpp', 'line_start': 1,
            'length': 20, 'terms': ['probe'], 'anchor_symbol': 'probe', 'blob_id': 'a' * 40}]}
        self.assertTrue(validate_request(value))
        for key, replacement in (('line_start', True), ('line_start', 0), ('length', True),
                                 ('anchor_symbol', 'other'), ('path', '../outside'), ('blob_id', 'a' * 39)):
            changed = json.loads(json.dumps(value)); changed['fragments'][0][key] = replacement
            with self.assertRaises(QualificationError):
                validate_request(changed)
        changed = json.loads(json.dumps(value)); changed['schema_version'] = 'cirrodata.fragment-request/v3'
        with self.assertRaises(QualificationError):
            validate_request(changed)
        changed = json.loads(json.dumps(value)); changed['fragments'][0]['offset'] = 0
        with self.assertRaises(QualificationError):
            validate_request(changed)

    def test_utf8_crlf_and_embedded_line_separators_keep_byte_addressing(self):
        raw = '// 中文\u2028not-a-newline\r\nint probe() { return 1; }\r\n'.encode()
        request = {'path': 'x.cpp', 'line_start': 2, 'anchor_symbol': 'probe'}
        offset = line_offset(raw, request)
        self.assertEqual(raw.index(b'int probe'), offset)
        with self.assertRaises(QualificationError):
            line_offset(b'char *s = "probe";\n', {**request, 'line_start': 1})
