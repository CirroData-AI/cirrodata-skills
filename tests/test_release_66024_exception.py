import copy
import tempfile
import unittest
from pathlib import Path

import yaml

from cirrodata_skills.release_binding import HISTORICAL_ATTEMPT_EXCEPTION
from cirrodata_skills.release_investigation_quality import (
    CHECKS, EXCEPTION_CASE, EXCEPTION_CHECK, validate_exception_score, validate_quality,
)


class HistoricalAttemptExceptionTest(unittest.TestCase):
    def fixture(self):
        row = {
            'case_id': EXCEPTION_CASE, 'cohort': 'extension', 'baseline_outcome': 'unavailable',
            'candidate_outcome': 'report_produced', 'baseline': None, 'candidate': None,
            'unclassified_context_paths': [],
            'gaps': ['original_contract_or_attempt_unavailable', 'approved_coverage_required'],
        }
        return {'status': 'blocked', 'checks': {key: key != EXCEPTION_CHECK for key in CHECKS},
                'attempt_denominator': 20, 'independent_supports': 13, 'scored_autonomous_cases': 12,
                'unscored_supported_cases': [EXCEPTION_CASE], 'extension_metrics': None,
                'cases': [row, *({'case_id': f'other-{n}'} for n in range(19))]}

    def test_sole_original_missing_attempt_is_retained(self):
        score = self.fixture()
        original = copy.deepcopy(score)
        validate_exception_score(score)
        self.assertEqual(score, original)

    def test_new_missing_evidence_and_modified_outcomes_fail_closed(self):
        mutations = [
            ('case list', lambda s: s['unscored_supported_cases'].append('other')),
            ('third gap', lambda s: s['cases'][0]['gaps'].append('initial_budget_mismatch')),
            ('unknown context', lambda s: s['cases'][0]['unclassified_context_paths'].append('x')),
            ('rewritten baseline', lambda s: s['cases'][0].update(baseline_outcome='report_produced')),
            ('shrunk denominator', lambda s: s.update(attempt_denominator=19)),
            ('rewritten quality status', lambda s: s.update(status='passed')),
        ]
        for name, mutate in mutations:
            with self.subTest(name=name):
                score = self.fixture()
                mutate(score)
                with self.assertRaises(ValueError):
                    validate_exception_score(score)

    def test_release_candidate_cannot_reuse_formal_exception(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'VERSION').write_text('0.18.0rc1\n')
            plan = root/'trial.yaml'
            plan.write_text(yaml.safe_dump({'release_quality_exception': HISTORICAL_ATTEMPT_EXCEPTION}))
            result = validate_quality(root, plan)
            self.assertEqual(result['status'], 'blocked')
            self.assertIn('limited', result['errors'][0])
