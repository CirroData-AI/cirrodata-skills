import copy
import json
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.investigation_cycle import append_action, action_status
from cirrodata_skills.investigation_explanations import validate_assessments
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from tests import test_investigation_feedback as feedback_fixtures


class ExplanationAssessmentTest(unittest.TestCase):
    def assess(self, workspace, source, selection, state, *, action_parent=None, fragment_parent=None):
        plan = append_action(workspace, 'test-run', Path(selection['action_request']), parent_sha256=action_parent)
        read = inspect_next(workspace, 'test-run', Path(selection['fragment_request']), parent_sha256=fragment_parent)
        row = {'explanation_id': 'entry_or_guard_owns_behavior', 'state': state,
               'reason': 'Exact source fragment exposes only the declaration; runtime guard remains unchecked.',
               'fragment_index': 0, 'excerpt_sha256': read['report']['fragments'][0]['excerpt_sha256']}
        request = source.parent / (state + '.json')
        request.write_text(json.dumps({'outcome': 'inconclusive', 'observation': 'Unreviewed source reasoning.',
            'fragment_report_sha256': read['sha256'], 'explanation_assessments': [row]}))
        resolved = append_action(workspace, 'test-run', request, parent_sha256=plan['sha256'])
        return resolved, read, request

    def test_exact_excerpt_assessments_are_append_only_and_conflicting_judgments_never_exclude_direction(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, source, _, question, selected = feedback_fixtures.InvestigationFeedbackTest().fixture(directory)
            source_hash = sha256_file(source)
            first, fragment, _ = self.assess(workspace, source, selected, 'supported_by_caller')
            original_hash = sha256_file(Path(first['report_path']))
            self.assess(workspace, source, selected, 'contradicted_by_caller',
                        action_parent=first['sha256'], fragment_parent=fragment['sha256'])
            feedback = hypothesis_feedback(workspace, 'test-run', source, source_hash)
            hypothesis = next(h for h in feedback['hypotheses'] if h['hypothesis_id'] == question['hypothesis_id'])
            explanation = hypothesis['explanations'][0]
            self.assertEqual('conflicting_caller_assessments', explanation['status'])
            self.assertEqual(2, len(explanation['history']))
            self.assertFalse(explanation['automatic_rejection'] or explanation['independent_review'])
            self.assertEqual(original_hash, sha256_file(Path(first['report_path'])))
            self.assertEqual(source_hash, sha256_file(source))
            self.assertEqual([], feedback['allowed_files'])
            self.assertFalse(feedback['automatic_mutation_authorized'])
            self.assertEqual('not_assessed', hypothesis['explanations'][1]['status'])

    def test_wrong_excerpt_duplicate_identity_and_bad_fragment_never_append_history(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, source, _, _, selected = feedback_fixtures.InvestigationFeedbackTest().fixture(directory)
            plan = append_action(workspace, 'test-run', Path(selected['action_request']))
            read = inspect_next(workspace, 'test-run', Path(selected['fragment_request']))
            row = {'explanation_id': 'declared_target_owns_behavior', 'state': 'unknown', 'reason': 'Not enough evidence.',
                   'fragment_index': 0, 'excerpt_sha256': read['report']['fragments'][0]['excerpt_sha256']}
            before = action_status(workspace, 'test-run')
            for updates in ({'excerpt_sha256': '0' * 64}, {'fragment_index': 7}, {'reason': '  '},
                            {'explanation_id': 'confirmed_root_cause'}, {'state': 'confirmed'}):
                bad = {**row, **updates}
                request = source.parent / 'bad-assessment.json'
                request.write_text(json.dumps({'outcome': 'inconclusive', 'observation': 'No authority.',
                    'fragment_report_sha256': read['sha256'], 'explanation_assessments': [bad]}))
                with self.assertRaises(QualificationError):
                    append_action(workspace, 'test-run', request, parent_sha256=plan['sha256'])
                self.assertEqual(before, action_status(workspace, 'test-run'))
            with self.assertRaises(QualificationError):
                validate_assessments({'explanation_assessments': [row, copy.deepcopy(row)]}, read['report'])

    def test_legacy_assessment_shape_remains_readable_and_no_labels_are_inferred(self):
        validate_assessments({'outcome': 'inconclusive'}, {'fragments': []})


if __name__ == '__main__':
    unittest.main()
