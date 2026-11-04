import hashlib,json,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXPECTED='b8c55672d446dbe1eb01c442a641add26f63f828'

class CleanInvestigationReplayTest(unittest.TestCase):
    def test_seventeen_reports_preserve_inputs_budgets_permissions_and_failed_comparison(self):
        root=ROOT/'evaluation/evidence/0.18.0/clean-b8c5567-v1'
        summary=json.loads((root/'summary.json').read_bytes())
        comparison=json.loads((root/'comparison.json').read_bytes())
        self.assertEqual(EXPECTED,summary['control_commit'])
        self.assertEqual(17,len(summary['cases']))
        self.assertEqual({'clues_found':13,'evidence_required':2},comparison['original_fifteen'])
        self.assertEqual({'clues_found':2},comparison['extension'])
        self.assertEqual(17,comparison['schemas_passed'])
        self.assertFalse(summary['held_out_claim'] or summary['runtime_executed'] or comparison['quality_metrics_calculated'])
        self.assertTrue(summary['prediction_reports_reused_without_regeneration'])
        self.assertIn("KeyError: 'features'",(root/'prediction-orchestrator-v1-failure.txt').read_text())
        checks=json.loads((root/'checks/inventory.json').read_bytes())
        self.assertEqual(EXPECTED,checks['control_commit'])
        self.assertEqual(634,checks['tests_passed'])
        for item in checks['files']:
            self.assertEqual(item['sha256'],hashlib.sha256((root/'checks'/item['path']).read_bytes()).hexdigest())
        self.assertIn('Ran 634 tests',(root/'checks/tests.txt').read_text())
        for item in json.loads((root/'inventory.json').read_bytes())['files']:
            raw=(root/item['path']).read_bytes()
            self.assertEqual(item['sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(item['size_bytes'],len(raw))
        for case in comparison['cases']:
            self.assertTrue(all(case[k] for k in ('frozen_input_equal','baseline_equal','query_equal','initial_budget_limits_equal','permissions_empty')))
            name=case['case_id']
            report_path=root/(name+'.report.json')
            report=json.loads(report_path.read_bytes())
            self.assertEqual(case['new_report_sha256'],hashlib.sha256(report_path.read_bytes()).hexdigest())
            contract=root/(name+'.contract.json')
            self.assertEqual(report['input_sha256'],hashlib.sha256(contract.read_bytes()).hexdigest())
            for key in ('allowed_files','allowed_test_files','required_tests'):
                self.assertEqual([],report[key])
            self.assertFalse(report['automatic_mutation_authorized'])
        cycles=json.loads((root/'generated-cycles.json').read_bytes())
        self.assertEqual(4,len(cycles['cases']))
        self.assertFalse(cycles['semantic_acceptance'] or cycles['independent_labels_consumed'])
        for case in cycles['cases']:
            self.assertEqual('assessed_unreviewed',case['status'])
            self.assertEqual(3,case['fresh_process_status_checks'])
            name=case['case_id']
            ready=json.loads((root/(name+'.action-ready.json')).read_bytes())
            assessment=json.loads((root/(name+'.action-assessment.json')).read_bytes())
            self.assertEqual(ready['parent_sha256'],assessment['parent_sha256'])
            self.assertEqual(ready['fragment_resume']['parent_sha256'],assessment['request']['fragment_report_sha256'])
            self.assertEqual('inconclusive',assessment['request']['outcome'])

    def test_nine_case_replay_and_six_branch_selection_comparisons_pass_without_runtime_claims(self):
        root=ROOT/'evaluation/evidence/0.18.0/cross-branch-b8c5567-v1'
        summary=json.loads((root/'summary.json').read_bytes())
        self.assertEqual(EXPECTED,summary['control_commit'])
        self.assertEqual('passed',summary['status'])
        self.assertEqual('passed',summary['nine_case_repository_replay'])
        self.assertEqual(6,summary['rows'])
        self.assertFalse(summary['new_held_out_claim'] or summary['runtime_executed'])
        replay=json.loads((root/'nine-case-replay.json').read_bytes())
        self.assertEqual('passed',replay['status'])
        self.assertTrue(replay['worktree_unchanged'])
        self.assertEqual(9,len(replay['cases']))
        for item in json.loads((root/'inventory.json').read_bytes())['files']:
            raw=(root/item['path']).read_bytes()
            self.assertEqual(item['sha256'],hashlib.sha256(raw).hexdigest())
        for branch in ('branch-3.1','branch-4.0','branch-4.1'):
            for family in ('fe','be'):
                row=json.loads((root/(branch+'-'+family+'.json')).read_bytes())
                self.assertTrue(all(row[k] for k in ('core_selection_same','diagnostics_same','companions_same','budget_same')))
                self.assertFalse(row['automatic_mutation_authorized'])
