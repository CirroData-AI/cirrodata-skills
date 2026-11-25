import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from evaluation.current_readiness import summarize, verify_first_pass, verify_engineering
from evaluation.investigation_arms import BoundReader

ROOT = Path(__file__).resolve().parents[1]
R2 = ROOT/'evaluation/r2-helper-chain-20261117-v1'


class CurrentReadinessTest(unittest.TestCase):
    def scoring(self):
        return tuple(json.loads((R2/name).read_text()) for name in ('comparison.json','followup-comparison.json','status.json'))

    def test_first_pass_remains_seven_and_assisted_body_cannot_backfill_it(self):
        c, f, s = self.scoring()
        self.assertEqual(7, verify_first_pass(c, f, s)['complete_hits'])
        for kind in ('count', 'assisted', 'joint', 'noise'):
            a, b, d = copy.deepcopy((c, f, s))
            if kind == 'count': a['first_pass']['complete_hits'] = 8
            elif kind == 'assisted': a['assisted_followup_merged_into_first_pass'] = True
            elif kind == 'joint': next(r for r in a['original_cases'] if '64803' in r['case_id'])['complete'] = True
            else: d['first_pass']['noise'] = [39, 85]
            with self.subTest(kind=kind), self.assertRaises(ValueError):verify_first_pass(a, b, d)

    def engineering(self, directory):
        root = Path(directory); candidate = 'a'*40; wheel = 'b'*64
        def save(name, value):
            path = root/name; path.write_text(json.dumps(value))
            return {'path': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        values = {
            'execution': {'candidate_commit':candidate,'returncode':0,'control_clean_before':True,'control_clean_after':True},
            'manifest': {'source_commit':candidate,'source_dirty':False,'artifacts':[{'sha256':wheel}]},
            'probe': {'candidate_commit':candidate,'status':'passed','wheel_sha256':wheel,'installed_only':True,
                'resume_read_only':True,'runtime_Doris':False,'required_tests':[],'allowed_files':[], 'cost':{'source_bytes':10}},
        }
        receipt = {'format':'r3-internal-package-evidence/v1','candidate_commit':candidate,'channel':'internal_unreleased',
            'package_execution':save('execution.json', values['execution']), 'release_manifest':save('manifest.json',values['manifest']),
            'installed_probe':save('probe.json',values['probe']), 'test_count':10,'CI':'not_executed','release_authorized':False}
        return root, candidate, values, receipt, save

    def test_real_package_binding_is_accepted_only_as_internal_engineering(self):
        with tempfile.TemporaryDirectory() as d:
            root, candidate, _, receipt, save = self.engineering(d)
            result = verify_engineering(BoundReader(root), save('receipt.json',receipt), candidate)
            self.assertEqual('passed', result['status'])
            self.assertEqual('not_executed', result['CI'])
            self.assertEqual('internal_unreleased', result['channel'])
            self.assertEqual('not_requested_no_old_approval_transfer',result['approval'])

    def test_wrong_commit_wheel_dirty_source_or_stale_approval_never_passes(self):
        for kind in ('target', 'manifest_commit', 'dirty', 'wheel', 'source_permission', 'stale_approval', 'CI'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as d:
                root, candidate, values, receipt, save = self.engineering(d)
                if kind == 'target':receipt['candidate_commit'] = 'c'*40
                elif kind == 'manifest_commit':values['manifest']['source_commit'] = 'c'*40
                elif kind == 'dirty':values['manifest']['source_dirty'] = True
                elif kind == 'wheel':values['probe']['wheel_sha256'] = 'c'*64
                elif kind == 'source_permission':values['probe']['allowed_files'] = ['src/value.cpp']
                elif kind == 'stale_approval':receipt['approvals'] = {'candidate_commit':'c'*40,'status':'approved'}
                else:receipt['CI'] = 'passed'
                receipt['release_manifest'] = save('manifest.json',values['manifest'])
                receipt['installed_probe'] = save('probe.json',values['probe'])
                with self.assertRaises(ValueError):verify_engineering(BoundReader(root),save('receipt.json',receipt),candidate)

    def test_changed_output_is_rejected_even_when_other_bindings_are_valid(self):
        with tempfile.TemporaryDirectory() as d:
            root, candidate, _, receipt, save = self.engineering(d)
            ref = save('receipt.json', receipt)
            (root/'probe.json').write_text('{}')
            with self.assertRaises(ValueError):verify_engineering(BoundReader(root),ref,candidate)

    def test_missing_package_remains_unexecuted(self):
        self.assertEqual('not_executed',verify_engineering(None,None,'a'*40)['status'])

    def test_summary_rejects_foreign_checkout_before_consuming_scores(self):
        inputs=ROOT/'evaluation/r3-release-consolidation-20261117/inputs.json'
        ref={'path':str(inputs.relative_to(ROOT)),'sha256':hashlib.sha256(inputs.read_bytes()).hexdigest()}
        with self.assertRaisesRegex(ValueError,'actual current checkout'):
            summarize(ROOT,ref,'0'*40)
