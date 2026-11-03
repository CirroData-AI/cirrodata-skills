import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'evaluation/global-investigation-labels-v3'


class ResponsibilityPacketTest(unittest.TestCase):
    def test_source_drafts_and_reviewer_assignment_never_confer_approval(self):
        raw = (PACKET/'review-packet.json').read_bytes()
        packet = json.loads(raw)
        request = json.loads((PACKET/'independent-review-request.json').read_bytes())
        prior = json.loads((ROOT/'evaluation/global-investigation-labels-v2/followup-draft.json').read_bytes())
        self.assertEqual(hashlib.sha256(raw).hexdigest(),request['packet_sha256'])
        self.assertEqual('kingstar158',request['reviewer'])
        self.assertFalse(request['approved'] or request['independence_attested'] or request['approval_authorizes_editing'])
        self.assertEqual({c['case_id'] for c in prior['cases']},{c['case_id'] for c in packet['cases']})
        self.assertEqual(15,len(packet['cases']))
        self.assertEqual(34,sum(len(c['citations']) for c in packet['cases']))
        self.assertIsNone(packet['responsibility_recall'])
        self.assertIsNone(packet['unrelated_context_fraction'])
        for case,original in zip(packet['cases'],prior['cases']):
            for key in ('case_id','baseline_commit','input_sha256','prediction_sha256','original_status'):
                self.assertEqual(original[key],case[key])
            for key in ('human_approved','metric_eligible','root_cause_confirmed','independent_review','domain_independently_approved'):
                self.assertIs(case[key],False)
            self.assertGreater(len(case['citations']),0)
            for c in case['citations']:
                self.assertEqual(hashlib.sha256(c['excerpt'].encode()).hexdigest(),c['excerpt_sha256'])
                self.assertEqual(c['end_line']-c['start_line']+1,len(c['excerpt'].splitlines()))

    def test_domain_shortfall_cannot_be_hidden_by_cross_layer_double_counting(self):
        coverage=json.loads((PACKET/'domain-coverage.json').read_bytes())
        self.assertEqual('blocked',coverage['status'])
        self.assertEqual(0,coverage['approved_labels'])
        self.assertEqual(6,len(coverage['domains']))
        ids=[cid for d in coverage['domains'] for cid in d['draft_case_ids']]
        self.assertEqual(15,len(ids))
        self.assertEqual(15,len(set(ids)))
        auth=next(d for d in coverage['domains'] if d['domain']=='auth/transaction')
        self.assertEqual(0,auth['draft_count'])
        self.assertEqual(2,auth['draft_shortfall'])
        self.assertTrue(all(d['approved_count']==0 for d in coverage['domains']))
