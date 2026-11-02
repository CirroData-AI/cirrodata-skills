import json
from pathlib import Path
import tempfile
import unittest

from tests import test_localization_investigation as fixture_module
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.qualification import QualificationError
from scripts.validate_artifact_contract import validate_path, fallback_validate

ROOT = Path(__file__).resolve().parents[1]


class FragmentSessionTest(unittest.TestCase):
    def test_publication_failure_never_creates_partial_report_or_replaces_history(self):
        from unittest.mock import patch
        from cirrodata_skills.investigation_session import publish_report
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'0001.json'
            with patch('cirrodata_skills.investigation_session.os.link', side_effect=OSError('interrupted')):
                with self.assertRaises(OSError):
                    publish_report(output, b'{"complete": true}')
            self.assertFalse(output.exists())
            self.assertEqual([],list(Path(directory).iterdir()))
            publish_report(output, b'{"complete": true}')
            with self.assertRaises(FileExistsError):
                publish_report(output,b'overwrite')
            self.assertEqual(b'{"complete": true}',output.read_bytes())

    def fixture(self, directory):
        workspace, repo = fixture_module.LocalizationInvestigationTest().fixture(Path(directory), 'decimal_shift fails',
            {'src/Large.cpp': '// filler\n' * 10000 + 'int target_func(int x) { return x; }\n'})
        request = workspace / 'inputs/test-run/fragments.json'
        request.write_text(json.dumps({'fragments': [{'path':'src/Large.cpp', 'offset':100000,
            'length':200, 'terms':['target_func']}]}))
        return workspace, repo, request

    def test_large_blob_resume_reuses_bound_fragment_and_preserves_first_report(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo, request = self.fixture(directory)
            first = inspect_next(workspace, 'test-run', request)
            original = Path(first['report_path']).read_bytes()
            self.assertGreater(first['report']['round_read_bytes'], 65536)
            self.assertTrue(first['report']['fragments'][0]['symbols'])
            second = inspect_next(workspace, 'test-run', request, parent_sha256=first['sha256'])
            self.assertEqual(0, second['report']['round_read_bytes'])
            self.assertEqual(first['report']['cumulative_read_bytes'], second['report']['cumulative_read_bytes'])
            self.assertTrue(second['report']['fragments'][0]['reused'])
            self.assertEqual(original, Path(first['report_path']).read_bytes())
            self.assertEqual([], second['report']['allowed_files'])
            result = validate_path(Path(second['report_path']), ROOT/'schemas')
            self.assertEqual('pass', result['status'])
            self.assertTrue(fallback_validate(second['report']))

    def test_stale_parent_and_invalid_request_do_not_append(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, request = self.fixture(directory)
            first = inspect_next(workspace, 'test-run', request)
            with self.assertRaises(QualificationError):
                inspect_next(workspace, 'test-run', request)
            payload = json.loads(request.read_text())
            payload['fragments'][0]['path'] = '../outside'
            request.write_text(json.dumps(payload))
            with self.assertRaises(QualificationError):
                inspect_next(workspace, 'test-run', request, parent_sha256=first['sha256'])
            self.assertEqual(1, len(list((workspace/'runs/test-run/investigation-v2').glob('*.json'))))

    def test_dirty_source_blocks_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo, request = self.fixture(directory)
            first = inspect_next(workspace, 'test-run', request)
            (repo/'src/Large.cpp').write_text('changed')
            from cirrodata_skills.repair_cycle_bootstrap import BootstrapError
            with self.assertRaises(BootstrapError):
                inspect_next(workspace, 'test-run', request, parent_sha256=first['sha256'])

    def test_failed_read_is_charged_and_active_lock_blocks(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, request = self.fixture(directory)
            payload = json.loads(request.read_text())
            payload['fragments'][0]['offset'] = 999999
            request.write_text(json.dumps(payload))
            with self.assertRaises(QualificationError):
                inspect_next(workspace, 'test-run', request)
            ledger = workspace/'runs/test-run/investigation-v2/reads.jsonl'
            charged = json.loads(ledger.read_text().splitlines()[0])['total']
            self.assertGreater(charged, 0)
            payload['fragments'][0]['offset'] = 100000
            request.write_text(json.dumps(payload))
            first = inspect_next(workspace, 'test-run', request)
            self.assertEqual(charged * 2, first['report']['cumulative_read_bytes'])
            lock = workspace/'runs/test-run/investigation-v2.lock'
            lock.mkdir()
            with self.assertRaises(QualificationError):
                inspect_next(workspace, 'test-run', request, parent_sha256=first['sha256'])

    def test_cli_is_read_only_and_schema_rejects_authority(self):
        from cirrodata_skills import cli
        import jsonschema
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, request = self.fixture(directory)
            first = inspect_next(workspace, 'test-run', request)
            schema = json.loads((ROOT/'schemas/fragment-investigation.schema.json').read_text())
            first['report']['allowed_files'] = ['src/Large.cpp']
            with self.assertRaises(jsonschema.ValidationError):
                jsonschema.validate(first['report'], schema)
            parser = cli.build_parser()
            args = parser.parse_args(['replay','inspect-fragments','--workspace',str(workspace),
                                     '--run-id','test-run','--request',str(request),'--parent-sha256',first['sha256']])
            self.assertFalse(hasattr(args, 'execute'))
