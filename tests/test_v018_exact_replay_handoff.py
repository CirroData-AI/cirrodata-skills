import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.operators.archive_v018_exact_control import consume
from evaluation.operators.archive_v018_member_navigation import inventory
from evaluation.operators.prepare_v018_exact_review import payload_sha


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evaluation/evidence/0.18.0/clean-3e39b40-v1'
REVIEW = ROOT / 'evaluation/global-investigation-labels-v4/review-requests/2026-11-06-clean-3e39b40-v1'


class ExactReplayHandoffTest(unittest.TestCase):
    def test_clean_replay_does_not_convert_engineering_pass_to_quality_pass(self):
        result = consume(EVIDENCE)
        self.assertEqual(result['control_commit'], '3e39b40ec3c37d869ace945588f36f5889685ed4')
        self.assertEqual(result['quality_status'], 'blocked')
        self.assertFalse(result['release_ready'])
        acceptance = json.loads((EVIDENCE / 'acceptance.json').read_bytes())
        self.assertEqual((acceptance['tests'], acceptance['structured_labels_verified'], acceptance['scored_cases']), (799, 1, 0))

    def test_unsigned_roles_preserve_exact_pending_payloads_and_complete_sources(self):
        self.assertEqual(inventory(REVIEW), 149)
        roles = json.loads((REVIEW / 'pending-five-source-roles.json').read_bytes())
        original = json.loads((ROOT / 'evaluation/global-investigation-labels-v4/review-submissions/2026-11-05-source-roles-pending-v2.json').read_bytes())
        originals = {r['case_id']: r for r in original['rows']}
        self.assertIsNone(roles['human_approval'])
        self.assertEqual(len(roles['rows']), 5)
        self.assertNotIn('community-66024-v1', [r['case_id'] for r in roles['rows']])
        for row in roles['rows']:
            self.assertEqual(row, originals[row['case_id']])
            self.assertEqual(payload_sha(row['payload']), row['payload_sha256'])
            self.assertIsNone(row['human_approval'])
        refs = json.loads((REVIEW / 'source-references.json').read_bytes())
        for rows in refs['cases'].values():
            for row in rows:
                content = (REVIEW / row['source']).read_bytes()
                self.assertEqual(hashlib.sha1(b'blob ' + str(len(content)).encode() + b'\0' + content).hexdigest(), row['blob_id'])

    def test_rank_blind_context_and_coverage_remain_unapproved(self):
        work = json.loads((REVIEW / 'paired-context-and-coverage-drafts.json').read_bytes())
        self.assertEqual(len(work['cases']), 17)
        self.assertFalse(work['quality_metrics_calculated'])
        for row in work['cases']:
            context = row['two_arm_context']
            self.assertEqual(context, sorted(context, key=lambda item: item['path']))
            self.assertTrue(all(set(item) == {'path', 'blob_id', 'classification'} for item in context))
            self.assertIsNone(row['human_approval'])
            self.assertIsNone(row['new_reviewer'])
            for key in ('domain', 'problem_family', 'cross_layer', 'assistance', 'human_approval'):
                self.assertIsNone(row['coverage_draft'][key])

    def test_rehashed_false_quality_promotion_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'archive'
            shutil.copytree(EVIDENCE, target)
            acceptance = json.loads((target / 'acceptance.json').read_bytes())
            acceptance['quality_status'] = 'passed'
            (target / 'acceptance.json').write_text(json.dumps(acceptance))
            manifest = json.loads((target / 'inventory.json').read_bytes())
            for item in manifest['files']:
                path = target / item['path']
                item.update(size_bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            (target / 'inventory.json').write_text(json.dumps(manifest))
            inventory(target)
            with self.assertRaises(AssertionError):
                consume(target)


if __name__ == '__main__':
    unittest.main()
