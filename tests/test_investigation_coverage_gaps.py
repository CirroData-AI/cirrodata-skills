import unittest

from evaluation.operators.audit_v018_coverage_gaps import coverage_gaps


class InvestigationCoverageGapsTest(unittest.TestCase):
    def fixture(self):
        case = {'case_id': 'synthetic', 'baseline_commit': 'a'*40, 'input_sha256': 'b'*64,
                'structured_label': {'synthetic_fixture_only': True}}
        consumption = {'cases': [case], 'quality_metrics_calculated': False, 'automatic_mutation_authorized': False}
        quality = {'cases': [{'case_id': case['case_id'], 'cohort': 'extension',
                             'gaps': ['approved_coverage_required']}], 'release_ready': False}
        fact = {'subject': {k: case[k] for k in ('case_id', 'baseline_commit', 'input_sha256')},
                'field': 'coverage:cross_layer', 'value': False}
        state = {'approved_facts': {'key': fact},
                 'fact_approval_provenance': {'key': [{'kind': 'synthetic_test_proof'}]}}
        return consumption, quality, state

    def test_reports_only_missing_fields_and_preserves_false_approval(self):
        data = self.fixture()
        report = coverage_gaps(*data)
        row = report['cases'][0]
        self.assertIs(False, row['confirmed_coverage_fields']['cross_layer'])
        self.assertNotIn('cross_layer', row['missing_coverage_fields'])
        self.assertIn('domain', row['missing_coverage_fields'])
        self.assertFalse(row['reapprove_verified_source_roles'])
        self.assertEqual(0, report['new_human_approvals'])
        self.assertEqual(['synthetic'], report['missing_coverage_only_case_ids'])

    def test_wrong_baseline_or_input_cannot_borrow_approved_fields(self):
        for field in ('baseline_commit', 'input_sha256'):
            consumption, quality, state = self.fixture()
            state['approved_facts']['key']['subject'][field] = 'f'*len(state['approved_facts']['key']['subject'][field])
            with self.assertRaisesRegex(ValueError, 'another baseline/input'):
                coverage_gaps(consumption, quality, state)

    def test_unavailable_and_unknown_cases_do_not_turn_into_coverage_only(self):
        for gap in ('original_contract_or_attempt_unavailable', 'new_or_disputed_judgments_unknown'):
            consumption, quality, state = self.fixture()
            quality['cases'][0]['gaps'].append(gap)
            report = coverage_gaps(consumption, quality, state)
            self.assertEqual([], report['missing_coverage_only_case_ids'])
            self.assertFalse(report['release_ready'])

    def test_mismatched_or_authorizing_inputs_are_rejected(self):
        for change in ('inventory', 'authority'):
            consumption, quality, state = self.fixture()
            if change == 'inventory': quality['cases'][0]['case_id'] = 'another'
            else: consumption['automatic_mutation_authorized'] = True
            with self.assertRaises(ValueError): coverage_gaps(consumption, quality, state)
