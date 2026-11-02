import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from tests import test_localization_investigation as fixtures
from evaluation.investigation_readiness import audit_drafts, replay_preflight, git


class InvestigationReadinessTest(unittest.TestCase):
    def fixture(self, root):
        _, repo = fixtures.LocalizationInvestigationTest().fixture(root,'decimal_shift')
        commit = git(repo,'rev-parse','HEAD').decode().strip()
        blob = git(repo,'rev-parse',commit+':src/Decimal.cpp').decode().strip()
        excerpt = git(repo,'cat-file','blob',blob).decode()
        lock = {'cases':[{'case_id':'case','baseline_commit':commit,'sha256':'a'*64}]}
        review = {'format':'evaluator-responsibility-review/v1','prediction_input':False,'historical_patch_used':False,
                  'cases':[{'case_id':'case','baseline_commit':commit,'input_sha256':'a'*64,
                            'metric_eligible':False,'human_approved':False,'root_cause_confirmed':False,
                            'citations':[{'path':'src/Decimal.cpp','blob_id':blob,'start_line':1,'end_line':1,
                                          'excerpt':excerpt,'excerpt_sha256':hashlib.sha256(excerpt.encode()).hexdigest()}]}]}
        return repo,commit,lock,review

    def test_verified_source_is_not_an_independently_approved_label(self):
        with tempfile.TemporaryDirectory() as temp:
            repo,commit,lock,review = self.fixture(Path(temp))
            report = audit_drafts(lock,review,{commit:repo})
            self.assertEqual(1,report['verified_citations'])
            self.assertEqual('blocked',report['status'])
            self.assertIsNone(report['responsibility_recall'])
            for field in ('human_approved','metric_eligible','root_cause_confirmed'):
                changed = copy.deepcopy(review); changed['cases'][0][field] = True
                with self.assertRaises(ValueError):
                    audit_drafts(lock,changed,{commit:repo})

    def test_hash_range_and_inventory_drift_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            repo,commit,lock,review = self.fixture(Path(temp))
            for field,value in [('blob_id','0'*40),('end_line',99),('excerpt','forged')]:
                changed = copy.deepcopy(review); changed['cases'][0]['citations'][0][field] = value
                with self.assertRaises(ValueError):
                    audit_drafts(lock,changed,{commit:repo})
            changed = copy.deepcopy(review); changed['cases'].append(changed['cases'][0])
            with self.assertRaises(ValueError):
                audit_drafts(lock,changed,{commit:repo})

    def test_replay_requires_clean_explicit_sources_and_control(self):
        with tempfile.TemporaryDirectory() as temp:
            repo,commit,lock,_ = self.fixture(Path(temp))
            self.assertEqual('ready_for_read_only_replay',replay_preflight(repo,lock,{commit:repo})['status'])
            self.assertEqual('blocked',replay_preflight(repo,lock,{})['status'])
            (repo/'untracked.txt').write_text('dirty')
            report = replay_preflight(repo,lock,{commit:repo})
            self.assertIn('control_worktree_not_clean',report['blockers'])
            self.assertFalse(report['execution_authorized'])
