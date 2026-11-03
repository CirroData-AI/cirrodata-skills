import hashlib,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class CloseoutEvidenceTest(unittest.TestCase):
    def test_three_branch_comparison_preserves_old_differences_and_new_stable_equality(self):
        root=ROOT/'evaluation/evidence/0.18.0/cross-branch-7e7b6d1-v2'
        old=json.loads((root/'summary.json').read_bytes())
        stable=json.loads((root/'stable-comparison.json').read_bytes())
        self.assertEqual('difference_requires_review',old['status'])
        self.assertEqual('passed',stable['status'])
        self.assertEqual('passed',stable['nine_case_repository_replay'])
        self.assertEqual(6,len(stable['rows']))
        self.assertEqual({'branch-3.1','branch-4.0','branch-4.1'},{r['branch'] for r in stable['rows']})
        self.assertFalse(stable['runtime_executed'] or stable['held_out_claim'])
        self.assertIn('KeyError',(root/'previous-failed-orchestration/check.log').read_text())
        for row in stable['rows']:
            self.assertTrue(all(row[k] for k in ('baseline_equal','query_equal','selection_equal','diagnostics_equal','companions_equal','budget_equal')))

    def test_clean_replay_preserves_cohorts_and_empty_permissions(self):
        root=ROOT/'evaluation/evidence/0.18.0/clean-7e7b6d1-v4'
        summary=json.loads((root/'summary.json').read_bytes())
        self.assertEqual(17,len(summary['cases']))
        self.assertEqual('7e7b6d1dda27a39adc2dc17a0e927043a963f69e',summary['control_commit'])
        self.assertFalse(summary['held_out_claim'] or summary['runtime_executed'])
        comparison=json.loads((root/'comparison.json').read_bytes())
        self.assertEqual({'clues_found':11,'evidence_required':4},comparison['original_fifteen'])
        for c in summary['cases']:
            p=root/(c['case_id']+'.report.json')
            self.assertEqual(c['report_sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
            r=json.loads(p.read_bytes())
            self.assertEqual([],r['allowed_files'])
            self.assertEqual([],r['allowed_test_files'])
            self.assertFalse(r['automatic_mutation_authorized'])

    def test_interrupted_recovery_retains_failed_read_costs_and_pending_review(self):
        root=ROOT/'evaluation/evidence/0.18.0/recovery-7e7b6d1-v2'
        cases=json.loads((root/'summary.json').read_bytes())['cases']
        self.assertEqual(2,len(cases))
        self.assertEqual(1,sum(c['active_interruption'] for c in cases))
        for c in cases:
            self.assertTrue(c['original_report_preserved'])
            self.assertEqual(0,c['identical_request_new_source_read_bytes'])
            self.assertLess(c['resumed_source_read_bytes'],c['cold_source_read_bytes'])
        interrupted=next(c for c in cases if c['active_interruption'])
        self.assertTrue(interrupted['interrupted_attempt']['status_rejected_stale_lock'])
        self.assertEqual(10666,interrupted['status']['charged_cache_read_bytes'])
        packet=ROOT/'evaluation/global-investigation-labels-v4/review-packet.json'
        request=json.loads((packet.parent/'independent-review-request.json').read_bytes())
        self.assertEqual(hashlib.sha256(packet.read_bytes()).hexdigest(),request['packet_sha256'])
        self.assertEqual(17,len(request['required_case_ids']))
        self.assertFalse(request['approved'] or request['metric_eligible'])
