import hashlib
import json
from pathlib import Path
import unittest


ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'evaluation/global-investigation-labels-v4'
BASE=PACKET/'review-submissions/2026-11-05-66024-kingstar158-approved-v2'
DRAFT=PACKET/'review-submissions/2026-11-05-66024-kingstar158-role-draft-v1'
CASE='community-66024-v1'


def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


class Personal66024ApprovalTest(unittest.TestCase):
    def test_approval_is_exact_and_append_only_with_complete_inventory(self):
        inventory=read(BASE/'inventory.json')
        actual={p.name for p in BASE.iterdir() if p.is_file() and p.name!='inventory.json'}
        self.assertEqual(actual,{r['path'] for r in inventory['files']})
        for row in inventory['files']:
            self.assertEqual(row['sha256'],sha(BASE/row['path']))
            self.assertEqual(row['size_bytes'],(BASE/row['path']).stat().st_size)
        draft=read(DRAFT/'draft.json');receipt=read(BASE/'approval-receipt.json')
        self.assertIsNone(draft['rows'][0]['human_approval'])
        self.assertEqual('draft',draft['status'])
        self.assertEqual('批准',receipt['verbatim_reply']);self.assertEqual([CASE],receipt['scope'])
        self.assertEqual(sha(DRAFT/'draft.json'),receipt['approved_draft_file_sha256'])
        self.assertEqual(draft['rows'][0]['payload_sha256'],receipt['approved_payload_sha256'])
        labels=read(BASE/'structured-labels.json')
        self.assertEqual(1,len(labels['cases']))
        label=labels['cases'][0]
        self.assertEqual(draft['rows'][0]['payload'],{k:v for k,v in label.items() if k!='human_approval'})
        self.assertEqual('kingstar158',label['human_approval']['reviewer'])
        self.assertEqual(receipt['approved_payload_sha256'],label['human_approval']['approved_payload_sha256'])

    def test_only_single_case_effective_record_changes_and_historical_attestations_are_projections(self):
        previous=read(PACKET/'review-submissions/2026-11-05-summary-v6.json')
        summary=read(BASE/'summary-v7.json')
        old={r['case_id']:r for r in previous['records']};new={r['case_id']:r for r in summary['records']}
        self.assertEqual(set(old),set(new));self.assertEqual(17,len(new))
        self.assertEqual(0,summary['new_case_responses'])
        for cid in old:
            if cid!=CASE:self.assertEqual(old[cid],new[cid])
        self.assertEqual('kingstar158',new[CASE]['reviewer'])
        case=read(BASE/'case-review.json')
        self.assertEqual(old[CASE]['record'],case['supersedes_review_record'])
        self.assertEqual(old[CASE]['sha256'],case['supersedes_review_sha256'])
        for name in ('historical-independence-projection','historical-attribution-projection'):
            projection=read(BASE/(name+'.json'));ref=projection['derivation']['source']
            self.assertEqual(ref['sha256'],sha(PACKET/ref['path']))
            original=read(PACKET/ref['path'])
            self.assertEqual(set(original['affected_case_ids'])-{CASE},set(projection['affected_case_ids']))
            self.assertEqual(10,len(projection['affected_case_ids']))
            self.assertFalse(projection['derivation']['new_human_response'])

    def test_verified_label_does_not_become_paired_success_coverage_or_authority(self):
        consumed=read(BASE/'consumption.json');quality=read(BASE/'quality-blocked.json')
        self.assertEqual(11,consumed['independent_responses'])
        self.assertEqual(1,consumed['structured_labels_verified'])
        self.assertEqual(17,quality['attempt_denominator'])
        self.assertEqual(1,quality['structured_labels_verified'])
        self.assertEqual(0,quality['scored_autonomous_cases']+quality['scored_assisted_cases'])
        self.assertEqual('blocked',quality['status']);self.assertIsNone(quality['original_metrics'])
        case=next(c for c in quality['cases'] if c['case_id']==CASE)
        self.assertEqual('unavailable',case['baseline_outcome'])
        self.assertIn('original_contract_or_attempt_unavailable',case['gaps'])
        self.assertIn('approved_coverage_required',case['gaps'])
        self.assertEqual([],case['unclassified_context_paths'])
        self.assertFalse(quality['quality_metrics_calculated'] or quality['release_ready'])
        self.assertEqual([],quality['allowed_files']);self.assertEqual([],quality['required_tests'])
        self.assertFalse(quality['automatic_mutation_authorized'])
        limits=read(BASE/'approval-receipt.json')['limitations']
        self.assertEqual('not_performed',limits['runtime_validation'])
        self.assertFalse(limits['counts_as_complete_paired_localization_success'])
        self.assertFalse(limits['counts_toward_twelve_case_gate'] or limits['counts_toward_six_domain_gate'])


if __name__=='__main__':unittest.main()
