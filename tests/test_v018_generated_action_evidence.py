import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'evaluation/evidence/0.18.0/generated-actions-development-v1'


class GeneratedActionEvidenceTest(unittest.TestCase):
    def read(self, name):
        return json.loads((EVIDENCE/name).read_bytes())

    def test_development_inventory_and_original_input_hashes_remain_bound(self):
        summary = self.read('summary.json')
        self.assertEqual('uncommitted_development_generated_action_recovery', summary['mode'])
        self.assertFalse(summary['quality_metrics_calculated'] or summary['independent_labels_consumed'] or summary['runtime_executed'])
        self.assertTrue(summary['source_worktree_unchanged'])
        locked = json.loads((ROOT/'evaluation/global-investigation-v1/input-lock.json').read_bytes())
        inputs = {c['case_id']: c['sha256'] for c in locked['cases']}
        self.assertEqual(4, len(summary['cases']))
        for case in summary['cases']:
            self.assertEqual(inputs[case['case_id']], case['input_sha256'])
            self.assertFalse(case['independent_label_consumed'] or case['root_cause_confirmed'])
        for item in self.read('inventory.json')['files']:
            raw = (EVIDENCE/item['path']).read_bytes()
            self.assertEqual(item['sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(item['size_bytes'], len(raw))
        self.assertEqual(summary['orchestrator_sha256'], hashlib.sha256((EVIDENCE/'orchestration/replay-v2.py').read_bytes()).hexdigest())
        self.assertIn('No module named', (EVIDENCE/'orchestration/replay-v1-failed.txt').read_text())

    def test_four_real_source_cycles_bind_generated_question_and_two_resume_chains(self):
        for case in self.read('summary.json')['cases']:
            prefix = case['case_id']
            report = self.read(prefix+'.investigation.json')
            contract_path = EVIDENCE/(prefix+'.contract.json')
            contract = json.loads(contract_path.read_bytes())
            self.assertEqual(report['input_sha256'], hashlib.sha256(contract_path.read_bytes()).hexdigest())
            self.assertEqual(case['input_sha256'], contract['evidence'][0]['sha256'])
            self.assertEqual(report['baseline_commit'], contract['repository']['base_sha'])
            questions = report['budget']['hypothesis_schedule']['query_proposals']
            self.assertEqual(case['selected_question_id'], questions[0]['id'])
            payload = {k: v for k, v in questions[0].items() if k != 'id'}
            self.assertEqual(questions[0]['id'], hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest())
            plan = self.read(prefix+'.plan.json')
            fragment = self.read(prefix+'.fragment.json')
            assessment = self.read(prefix+'.assessment.json')
            pending = self.read(prefix+'.pending.json')
            ready = self.read(prefix+'.ready.json')
            resolved = self.read(prefix+'.resolved.json')
            self.assertEqual(questions[0]['hypothesis_id'], plan['hypothesis_id'])
            self.assertEqual('read_pending_fragments', pending['next_step']['step'])
            self.assertEqual('assess_existing_fragments', ready['next_step']['step'])
            self.assertEqual(fragment['request_sha256'], plan['request']['fragment_request']['sha256'])
            self.assertEqual(ready['parent_sha256'], ready['next_step']['action_parent_sha256'])
            self.assertEqual(ready['fragment_resume']['parent_sha256'], ready['next_step']['fragment_parent_sha256'])
            self.assertEqual(ready['parent_sha256'], assessment['parent_sha256'])
            self.assertEqual('inconclusive', assessment['request']['outcome'])
            self.assertEqual(ready['fragment_resume']['parent_sha256'], assessment['request']['fragment_report_sha256'])
            self.assertEqual('assessed_unreviewed', resolved['state'])
            for value in (report, plan, fragment, assessment, resolved):
                self.assertEqual([], value['allowed_files'])
                self.assertFalse(value['automatic_mutation_authorized'])
