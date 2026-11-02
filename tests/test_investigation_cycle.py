import json
from pathlib import Path
import tempfile
import unittest

from tests import test_localization_investigation as fixtures
from cirrodata_skills.investigation_cycle import append_action, action_status
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from cirrodata_skills.qualification import QualificationError
from scripts.build_repo_index import build_index
from scripts.validate_artifact_contract import validate_path

ROOT = Path(__file__).resolve().parents[1]


class InvestigationCycleTest(unittest.TestCase):
    def test_schema_valid_orphan_resolution_is_rejected_by_status(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, request, _ = self.fixture(directory)
            first = append_action(workspace,'test-run',request)
            path = Path(first['report_path'])
            payload = json.loads(path.read_bytes())
            payload['state'] = 'terminated_blocked'
            payload['request'] = {'terminate_reason':'No preceding plan exists'}
            path.write_text(json.dumps(payload))
            self.assertEqual('pass',validate_path(path,ROOT/'schemas')['status'])
            with self.assertRaisesRegex(QualificationError,'no matching pending'):
                action_status(workspace,'test-run')

    def test_recovery_revalidates_assessment_evidence_not_just_hash_chain(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, request, fragments = self.fixture(directory)
            first = append_action(workspace,'test-run',request)
            read = inspect_next(workspace,'test-run',fragments)
            assess = request.parent/'assess.json'
            assess.write_text(json.dumps({'outcome':'supports','observation':'local clue only',
                                          'fragment_report_sha256':read['sha256']}))
            second = append_action(workspace,'test-run',assess,parent_sha256=first['sha256'])
            path = Path(second['report_path'])
            payload = json.loads(path.read_bytes())
            payload['request']['fragment_report_sha256'] = '0'*64
            path.write_text(json.dumps(payload))
            with self.assertRaisesRegex(QualificationError,'lacks matching fragment'):
                action_status(workspace,'test-run')

    def test_pending_summary_and_termination_preserve_history_and_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, request, _ = self.fixture(directory)
            initial = action_status(workspace,'test-run')
            self.assertEqual('not_started',initial['state'])
            first = append_action(workspace,'test-run',request)
            original = Path(first['report_path']).read_bytes()
            summary = action_status(workspace,'test-run')
            self.assertEqual(first['sha256'],summary['parent_sha256'])
            self.assertIsNotNone(summary['pending'])
            cancel = request.parent/'terminate.json'
            cancel.write_text(json.dumps({'terminate_reason':'Required symbol is absent; stop and preserve failure.'}))
            ended = append_action(workspace,'test-run',cancel,parent_sha256=first['sha256'])
            state = action_status(workspace,'test-run')
            self.assertEqual('terminated_blocked',state['state'])
            self.assertIsNone(state['pending'])
            self.assertEqual(summary['fragment_resume'],state['fragment_resume'])
            self.assertEqual(1,state['history_counts']['terminated_blocked'])
            self.assertEqual(original,Path(first['report_path']).read_bytes())
            with self.assertRaises(QualificationError):
                append_action(workspace,'test-run',cancel,parent_sha256=ended['sha256'])
            self.assertEqual(3,append_action(workspace,'test-run',request,parent_sha256=ended['sha256'])['report']['sequence'])

    def fixture(self, directory):
        workspace, repo = fixtures.LocalizationInvestigationTest().fixture(Path(directory), 'decimal_shift(0) returns wrong value')
        index = Path(directory)/'index'
        build_index(repo,index,65536,False,[],True)
        source = investigate_run(workspace,'test-run',relation_index=index)
        inputs = workspace/'inputs/test-run'
        source_path = inputs/'investigation.json'
        source_path.write_text(json.dumps(source))
        fragments = inputs/'fragments.json'
        fragments.write_text(json.dumps({'fragments':[{'path':'src/Decimal.cpp','offset':0,'length':200,'terms':['decimal_shift']}]}))
        request = inputs/'action.json'
        request.write_text(json.dumps({'source_report':{'path':str(source_path),'sha256':sha256_file(source_path)},
            'hypothesis_id':source['budget']['hypothesis_schedule']['hypotheses'][0]['id'],
            'purpose':'Does the body implement the reported input/output operation?',
            'fragment_request':{'path':str(fragments),'sha256':sha256_file(fragments)}}))
        return workspace, request, fragments

    def test_explicit_plan_read_assess_cycle_preserves_original_and_no_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, request, fragments = self.fixture(directory)
            first = append_action(workspace,'test-run',request)
            original = Path(first['report_path']).read_bytes()
            self.assertEqual('awaiting_fragments',first['report']['state'])
            with self.assertRaises(QualificationError):
                append_action(workspace,'test-run',request,parent_sha256=first['sha256'])
            read = inspect_next(workspace,'test-run',fragments)
            assessment = request.parent/'assessment.json'
            assessment.write_text(json.dumps({'outcome':'inconclusive','observation':'The body is a clue, not confirmed responsibility.',
                                               'fragment_report_sha256':read['sha256']}))
            second = append_action(workspace,'test-run',assessment,parent_sha256=first['sha256'])
            self.assertEqual('assessed_unreviewed',second['report']['state'])
            self.assertFalse(second['report']['root_cause_confirmed'])
            self.assertEqual([],second['report']['allowed_files'])
            self.assertEqual(original,Path(first['report_path']).read_bytes())
            self.assertEqual('pass',validate_path(Path(second['report_path']),ROOT/'schemas')['status'])
            third = append_action(workspace,'test-run',request,parent_sha256=second['sha256'])
            self.assertEqual(3,third['report']['sequence'])

    def test_wrong_hypothesis_and_unrelated_fragment_cannot_complete_action(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, request, fragments = self.fixture(directory)
            payload = json.loads(request.read_bytes())
            good = payload['hypothesis_id']
            payload['hypothesis_id'] = '0'*16
            request.write_text(json.dumps(payload))
            with self.assertRaises(QualificationError):
                append_action(workspace,'test-run',request)
            payload['hypothesis_id'] = good
            request.write_text(json.dumps(payload))
            first = append_action(workspace,'test-run',request)
            changed = json.loads(fragments.read_bytes()); changed['fragments'][0]['length'] = 100
            fragments.write_text(json.dumps(changed))
            read = inspect_next(workspace,'test-run',fragments)
            assessment = request.parent/'assessment.json'
            assessment.write_text(json.dumps({'outcome':'supports','observation':'wrong request',
                                               'fragment_report_sha256':read['sha256']}))
            with self.assertRaisesRegex(QualificationError,'pending request'):
                append_action(workspace,'test-run',assessment,parent_sha256=first['sha256'])
            self.assertEqual(1,len(list((workspace/'runs/test-run/investigation-actions').glob('*.json'))))


if __name__ == '__main__':
    unittest.main()
