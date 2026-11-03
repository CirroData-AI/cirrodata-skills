import copy
import hashlib
import json
import shlex
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests import test_investigation_cycle as cycle_fixtures
from cirrodata_skills.investigation_cycle import append_action, action_status
from cirrodata_skills.investigation_guidance import investigation_guidance
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.qualification import QualificationError


class InvestigationGuidanceTest(unittest.TestCase):
    def test_pending_read_then_assessment_and_resolution_use_separate_parents(self):
        with tempfile.TemporaryDirectory(prefix='guidance space ') as directory:
            workspace, request, fragments = cycle_fixtures.InvestigationCycleTest().fixture(directory)
            initial = investigation_guidance(workspace, 'test-run')
            self.assertEqual('select_explicit_question', initial['next_step']['step'])
            planned = append_action(workspace, 'test-run', request)
            waiting = investigation_guidance(workspace, 'test-run')
            self.assertEqual('read_pending_fragments', waiting['next_step']['step'])
            command = shlex.split(waiting['next_step']['command'])
            self.assertEqual(str(fragments), command[command.index('--request')+1])
            self.assertNotIn('--parent-sha256', command)
            observed = inspect_next(workspace, 'test-run', fragments)
            before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in workspace.rglob('*') if p.is_file()}
            ready = investigation_guidance(workspace, 'test-run')
            after = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in workspace.rglob('*') if p.is_file()}
            self.assertEqual(before, after)
            next_step = ready['next_step']
            self.assertEqual('assess_existing_fragments', next_step['step'])
            self.assertEqual('', next_step['command'])
            self.assertEqual(planned['sha256'], next_step['action_parent_sha256'])
            self.assertEqual(observed['sha256'], next_step['fragment_parent_sha256'])
            template = next_step['request_template']
            self.assertEqual(observed['sha256'], template['fragment_report_sha256'])
            self.assertFalse(next_step['automatic_execution'])
            self.assertEqual([], next_step['allowed_files'])
            assessment = request.parent/'assessment.json'
            assessment.write_text(json.dumps({**template, 'observation': 'Caller checked the body; counterevidence remains.'}))
            append_action(workspace, 'test-run', assessment, parent_sha256=planned['sha256'])
            resolved = investigation_guidance(workspace, 'test-run')
            self.assertEqual('select_explicit_question', resolved['next_step']['step'])
            self.assertEqual('assessed_unreviewed', resolved['state'])

    def test_unrelated_latest_read_is_not_presented_as_evidence_for_pending_action(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, request, fragments = cycle_fixtures.InvestigationCycleTest().fixture(directory)
            append_action(workspace, 'test-run', request)
            other = fragments.parent/'other.json'
            payload = json.loads(fragments.read_bytes())
            payload['fragments'][0]['length'] = 100
            other.write_text(json.dumps(payload))
            observed = inspect_next(workspace, 'test-run', other)
            guidance = investigation_guidance(workspace, 'test-run')['next_step']
            self.assertEqual('read_pending_fragments', guidance['step'])
            command = shlex.split(guidance['command'])
            self.assertEqual(observed['sha256'], command[command.index('--parent-sha256')+1])

    def test_exhausted_budget_can_assess_existing_match_but_cannot_read_again(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, request, fragments = cycle_fixtures.InvestigationCycleTest().fixture(directory)
            append_action(workspace, 'test-run', request)
            exhausted = action_status(workspace, 'test-run')
            exhausted['fragment_resume']['status'] = 'budget_exhausted'
            with patch('cirrodata_skills.investigation_guidance.action_status', return_value=exhausted):
                guidance = investigation_guidance(workspace, 'test-run')['next_step']
            self.assertEqual('blocked_read_budget', guidance['step'])
            self.assertEqual('', guidance['command'])
            self.assertIn('blocked_termination', guidance)
            inspect_next(workspace, 'test-run', fragments)
            exhausted = action_status(workspace, 'test-run')
            exhausted['fragment_resume']['status'] = 'budget_exhausted'
            with patch('cirrodata_skills.investigation_guidance.action_status', return_value=exhausted):
                guidance = investigation_guidance(workspace, 'test-run')['next_step']
            self.assertEqual('assess_existing_fragments', guidance['step'])

    def test_concurrent_status_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, _, _ = cycle_fixtures.InvestigationCycleTest().fixture(directory)
            original = action_status(workspace, 'test-run')
            changed = copy.deepcopy(original)
            changed['records'] = 1
            with patch('cirrodata_skills.investigation_guidance.action_status', side_effect=[original, changed]):
                with self.assertRaisesRegex(QualificationError, 'changed while preparing'):
                    investigation_guidance(workspace, 'test-run')
