import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.operators.prepare_v018_66024_pending import checked_packet, payload_from_form, PACKET


ROOT=Path(__file__).resolve().parents[1]
DRAFT=ROOT/'evaluation/global-investigation-labels-v4/review-submissions/2026-11-05-66024-kingstar158-role-draft-v1'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


class Pending66024DraftTest(unittest.TestCase):
    def read(self,name):return json.loads((DRAFT/name).read_bytes())

    def test_independent_hash_recomputation_and_complete_material_inventory(self):
        package=self.read('draft.json');hashes=self.read('hashes.json')
        def canonical(value):
            return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('utf-8')).hexdigest()
        self.assertEqual(hashes['bundle_file_sha256'],sha(DRAFT/'draft.json'))
        self.assertEqual(hashes['bundle_canonical_sha256'],canonical(package))
        self.assertEqual(hashes['payload_sha256'],canonical(package['rows'][0]['payload']))
        self.assertEqual(hashes['payload_sha256'],package['rows'][0]['payload_sha256'])
        inventory=self.read('inventory.json')
        actual={p.name for p in DRAFT.iterdir() if p.is_file() and p.name!='inventory.json'}
        self.assertEqual(actual,{r['path'] for r in inventory['files']})
        for row in inventory['files']:
            self.assertEqual(row['sha256'],sha(DRAFT/row['path']))
            self.assertEqual(row['size_bytes'],(DRAFT/row['path']).stat().st_size)

    def test_one_case_remains_pending_with_all_limitations_and_no_permissions(self):
        value=self.read('draft.json')
        self.assertEqual(['community-66024-v1'],value['scope'])
        self.assertEqual('draft',value['status'])
        self.assertEqual(1,len(value['rows']))
        self.assertIsNone(value['rows'][0]['human_approval'])
        self.assertFalse(value['human_approved'] or value['quality_metrics_calculated'])
        self.assertEqual(0,value['new_structured_labels_approved'])
        limits=value['limitations']
        self.assertEqual('unavailable',limits['old_contract_status'])
        self.assertEqual('not_performed',limits['runtime_validation'])
        self.assertFalse(any(limits[k] for k in ('counts_as_complete_paired_localization_success',
            'counts_toward_twelve_case_gate','counts_toward_six_domain_gate','other_cases_approved')))
        self.assertEqual([],value['allowed_files'])
        self.assertEqual([],value['required_tests'])
        self.assertFalse(value['automatic_mutation_authorized'] or value['approval_authorizes_release'])
        self.assertIn('不反对生成待本人核对哈希的草案',value['approval_interpretation'])

    def test_exact_submission_roles_companions_and_tag_counterexample_preserved(self):
        value=self.read('draft.json');row=value['rows'][0];payload=row['payload']
        case=checked_packet(PACKET)
        normalized,roles,reasons=payload_from_form(case,(PACKET/'review-form.md').read_text())
        self.assertEqual(normalized,payload)
        self.assertEqual(roles,row['source_roles']);self.assertEqual(reasons,row['source_rationales'])
        self.assertEqual((PACKET/'review-form.md').read_bytes(),(DRAFT/'source-submission.md').read_bytes())
        self.assertEqual(value['source_submission_sha256'],sha(DRAFT/'source-submission.md'))
        group=payload['responsibility_groups'][0]
        self.assertEqual([1,2,3,8],[len(group['required_files']),len(group['required_companions']),
                                   len(group['read_only_context']),len(payload['unrelated_paths'])])
        self.assertEqual({'QueryStatsAction.java','test_http_meta_databases_auth.groovy'},
                         {Path(p).name for p in group['required_companions']})
        self.assertFalse(set(group['required_companions'])&set(group['read_only_context']))
        tag='fe/fe-core/src/main/java/org/apache/doris/resource/Tag.java'
        self.assertIn(tag,payload['unrelated_paths'])
        self.assertIn('关键词',row['source_rationales'][tag])
        self.assertEqual([],payload['relevant_context_paths'])
        self.assertEqual(14,len(payload['source_blobs']))

    def test_original_source_drift_unresolved_role_and_missing_row_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            packet=Path(directory)/'packet';shutil.copytree(PACKET,packet)
            item=next((packet/'sources').iterdir())
            item.write_bytes(item.read_bytes()+b'changed')
            with self.assertRaisesRegex(ValueError,'original review packet bytes drifted'):
                checked_packet(packet)
        case=checked_packet(PACKET);text=(PACKET/'review-form.md').read_text()
        with self.assertRaisesRegex(ValueError,'unresolved source role'):
            payload_from_form(case,text.replace('| 必要 companion |','| 证据不足 |',1))
        with self.assertRaisesRegex(ValueError,'all frozen context paths'):
            payload_from_form(case,'\n'.join(line for line in text.splitlines() if not line.startswith('| `be/test/')))


if __name__=='__main__':unittest.main()
