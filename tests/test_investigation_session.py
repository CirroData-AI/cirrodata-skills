import json
from pathlib import Path
import tempfile
import unittest

from tests import test_localization_investigation as fixture_module
from cirrodata_skills.investigation_session import inspect_next, fragment_status
from cirrodata_skills.qualification import QualificationError
from scripts.validate_artifact_contract import validate_path, fallback_validate

ROOT = Path(__file__).resolve().parents[1]


class FragmentSessionTest(unittest.TestCase):
    def test_blob_cache_reuses_distinct_ranges_and_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, request = self.fixture(directory)
            first = inspect_next(workspace,'test-run',request)
            payload = json.loads(request.read_bytes())
            payload['fragments'][0]['offset'] = 99990
            request.write_text(json.dumps(payload))
            second = inspect_next(workspace,'test-run',request,parent_sha256=first['sha256'])
            self.assertEqual(0,second['report']['round_read_bytes'])
            self.assertGreater(second['report']['cache_read_bytes'],0)
            self.assertEqual(first['report']['cumulative_read_bytes'],second['report']['cumulative_read_bytes'])
            blob = second['report']['fragments'][0]['blob_id']
            cached = workspace/'runs/test-run/investigation-v2/blobs'/blob
            raw = cached.read_bytes()
            cached.write_bytes(b'x'+raw[1:])
            payload['fragments'][0]['offset'] = 99980
            request.write_text(json.dumps(payload))
            with self.assertRaisesRegex(QualificationError,'hash mismatch'):
                inspect_next(workspace,'test-run',request,parent_sha256=second['sha256'])
            self.assertEqual(2,len(list((workspace/'runs/test-run/investigation-v2').glob('*.json'))))
            state = fragment_status(workspace,'test-run')
            self.assertEqual(len(raw)*2,state['charged_cache_read_bytes'])

    def test_status_rejects_sequence_and_accounting_drift(self):
        for field, replacement in [('sequence',2), ('cumulative_read_bytes',0), ('round_read_bytes',4194305)]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                workspace, _, request = self.fixture(directory)
                first = inspect_next(workspace,'test-run',request)
                path = Path(first['report_path'])
                payload = json.loads(path.read_bytes())
                payload[field] = replacement
                path.write_text(json.dumps(payload))
                with self.assertRaises(QualificationError):
                    fragment_status(workspace,'test-run')

    def test_status_rejects_concurrent_history_change(self):
        from unittest.mock import patch
        from cirrodata_skills import investigation_session as module
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, request = self.fixture(directory)
            first = inspect_next(workspace,'test-run',request)
            verify = module.verify_contract
            calls = []
            def racing_verify(**kwargs):
                result = verify(**kwargs)
                calls.append(True)
                if len(calls) == 2:
                    Path(first['report_path']).write_bytes(b'{}')
                return result
            with patch.object(module,'verify_contract',side_effect=racing_verify):
                with self.assertRaisesRegex(QualificationError,'history changed'):
                    fragment_status(workspace,'test-run')

    def test_budget_exhaustion_is_not_reported_as_ready_for_new_reads(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, _ = self.fixture(directory)
            run = workspace/'runs/test-run'
            history = run/'investigation-v2'
            history.mkdir()
            from cirrodata_skills.repair_cycle_bootstrap import sha256_file
            bound = sha256_file(run/'repair-cycle-input.json')
            records = [{'input_sha256':bound,'bytes':1048576,'total':1048576*i} for i in range(1,17)]
            (history/'reads.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records))
            state = fragment_status(workspace,'test-run')
            self.assertEqual('budget_exhausted',state['status'])
            self.assertEqual(0,state['remaining_read_bytes'])
            self.assertEqual(16777216,state['unreported_read_bytes'])

    def test_resume_status_is_read_only_and_preserves_pending_files(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, request = self.fixture(directory)
            run = workspace/'runs/test-run'
            initial = fragment_status(workspace,'test-run')
            self.assertIsNone(initial['parent_sha256'])
            self.assertFalse((run/'investigation-v2').exists())
            first = inspect_next(workspace,'test-run',request)
            pending = run/'investigation-v2/.pending-interrupted'
            pending.write_bytes(b'partial')
            before = {str(p):p.read_bytes() for p in run.rglob('*') if p.is_file()}
            state = fragment_status(workspace,'test-run')
            self.assertEqual(first['sha256'],state['parent_sha256'])
            self.assertEqual(1,state['completed_rounds'])
            self.assertEqual(1,state['pending_publications'])
            self.assertFalse(state['automatic_mutation_authorized'])
            self.assertEqual(before,{str(p):p.read_bytes() for p in run.rglob('*') if p.is_file()})
            (run/'investigation-v2.lock').mkdir()
            with self.assertRaises(QualificationError):
                fragment_status(workspace,'test-run')
            self.assertTrue((run/'investigation-v2.lock').exists())

    def test_resume_status_rejects_chain_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, request = self.fixture(directory)
            first = inspect_next(workspace,'test-run',request)
            path = Path(first['report_path'])
            report = json.loads(path.read_bytes())
            report['producer_sha256'] = '0'*64
            path.write_text(json.dumps(report))
            with self.assertRaises(QualificationError):
                fragment_status(workspace,'test-run')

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
            state = fragment_status(workspace,'test-run')
            self.assertEqual(charged,state['unreported_read_bytes'])
            self.assertEqual(charged,state['charged_read_bytes'])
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
