import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import yaml

from cirrodata_skills.release_investigation_quality import validate_quality, CHECKS
from scripts import release_readiness

ROOT=Path(__file__).resolve().parents[1]


class ReleaseInvestigationQualityTest(unittest.TestCase):
    def fixture(self, root):
        """Synthetic binding contract only; these are not independent labels."""
        (root/'VERSION').write_text('0.18.0rc1')
        self.root=root
        def write(name, value):
            p=root/name;p.write_text(json.dumps(value,indent=2)+'\n')
            return {'path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        self.write=write
        binding={'schema_version':'cirrodata.release-candidate-binding/v1','candidate_commit':'a'*40,'product_fingerprint':'b'*64}
        thresholds=ROOT/'evaluation/global-investigation-v1/thresholds-v1.json'
        target=root/'thresholds.json';target.write_bytes(thresholds.read_bytes())
        threshold_ref={'path':target.name,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
        from evaluation.investigation_scoring import PROTOCOL_V2
        # Freeze exact canonical protocol bytes, rather than depending on JSON whitespace.
        protocol_file=ROOT/'evaluation/global-investigation-v1/scoring-protocol-v2.json'
        (root/'protocol.json').write_bytes(protocol_file.read_bytes())
        protocol_ref={'path':'protocol.json','sha256':hashlib.sha256(protocol_file.read_bytes()).hexdigest()}
        cases={};locks=[]
        for i in range(12):
            cid=f'synthetic-{i}'
            contract=write(f'contract-{i}.json',{'repository':{'base_sha':'c'*40}})
            report=write(f'report-{i}.json',{'run_id':cid,'input_sha256':contract['sha256'],'baseline_commit':'c'*40,
                'budget':{'max_files':11,'max_inspected_files':64,'max_blob_bytes':65536,'max_source_bytes':262144,
                    'max_terms':12,'inspected_bytes':20,'total_search_probes':1},'automatic_mutation_authorized':False,
                'allowed_files':[],'allowed_test_files':[],'required_tests':[]})
            cases[cid]={'control_commit':'a'*40,'contract':contract,'report':report}
            locks.append({'case_id':cid})
        arm=write('candidate.json',{'format':'investigation-evaluation-arm/v2','arm':'candidate','cases':cases})
        base=write('baseline.json',{'fixture':'synthetic baseline'})
        summary=write('reviews.json',{'fixture':'unit-only review binding'})
        q={'format':'investigation-paired-quality/v2','status':'passed','quality_metrics_calculated':True,
            'checks':{k:True for k in CHECKS},'prediction_input':False,'automatic_mutation_authorized':False,
            'allowed_files':[],'required_tests':[],'scored_autonomous_cases':12,'attempt_denominator':12,
            'domain_counts':{k:2 for k in ('FE analysis/rewrite','BE scalar/execution','LOAD/protocol',
                'storage/recovery','catalog/schema-change','auth/transaction')},
            'original_metrics':{'candidate':{'responsibility_group_recall':8/9},'recall_delta':0.2,'unrelated_context_delta':-0.1},
            'scoring_protocol':PROTOCOL_V2,'candidate_manifest_sha256':arm['sha256'],
            'baseline_manifest_sha256':base['sha256'],'summary_sha256':summary['sha256'],
            'thresholds_sha256':threshold_ref['sha256'],'scoring_protocol_sha256':protocol_ref['sha256']}
        proof={'format':'cirrodata.release-investigation-quality/v1','candidate_binding':binding,
            'quality_report':write('quality.json',q),'candidate_manifest':arm,'baseline_manifest':base,
            'review_summary':summary,'thresholds':threshold_ref,'scoring_protocol':protocol_ref,
            'input_locks':[write('locks.json',{'cases':locks})],
            'labels':[write('labels.json',{'fixture':'synthetic only, not release evidence'})]}
        plan=root/'plan.yaml';plan.write_text(yaml.safe_dump({'candidate_binding':binding,
            'investigation_quality':write('proof.json',proof)}))
        return plan,proof,q

    def reseal(self, plan, proof, q):
        proof['quality_report']=self.write('quality.json',q)
        value=yaml.safe_load(plan.read_text());value['investigation_quality']=self.write('proof.json',proof)
        plan.write_text(yaml.safe_dump(value))

    def test_valid_exported_binding_and_post_hash_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan,proof,q=self.fixture(root)
            self.assertEqual('passed',validate_quality(root,plan)['status'])
            (root/'labels.json').write_text('{}')
            self.assertEqual('blocked',validate_quality(root,plan)['status'])

    def test_failed_forged_metrics_stale_candidate_and_changed_budget_are_blocked(self):
        for failure in ('failed','metric','stale_candidate','budget'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as d:
                root=Path(d);plan,proof,q=self.fixture(root)
                if failure=='failed':q['status']='failed'
                elif failure=='metric':q['original_metrics']['candidate']['responsibility_group_recall']=0.56
                else:
                    arm=json.loads((root/'candidate.json').read_text())
                    if failure=='stale_candidate':arm['cases']['synthetic-0']['control_commit']='d'*40
                    else:
                        ref=arm['cases']['synthetic-0']['report'];r=json.loads((root/ref['path']).read_text())
                        r['budget']['max_blob_bytes']=1048576;arm['cases']['synthetic-0']['report']=self.write(ref['path'],r)
                    proof['candidate_manifest']=self.write('candidate.json',arm);q['candidate_manifest_sha256']=proof['candidate_manifest']['sha256']
                self.reseal(plan,proof,q)
                self.assertEqual('blocked',validate_quality(root,plan)['status'])

    def test_engineering_and_approvals_alone_cannot_make_018_ready_stable_is_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan=root/'plan.yaml';plan.write_text('{}')
            manifest=root/'manifest.json'
            for version in ('0.18.0rc1','0.18.0','0.17.0'):
                (root/'VERSION').write_text(version)
                manifest.write_text(json.dumps({'product_version':version,'source_dirty':False,'source_commit':'a'*40}))
                def git(_root,*args):return subprocess.CompletedProcess(args,0,'a'*40 if args[0]=='rev-parse' else '', '')
                with patch.object(release_readiness,'validate_archive',return_value=[]),\
                     patch.object(release_readiness,'validate_team_trial',return_value=([],{})),\
                     patch('cirrodata_skills.release_binding.validate_binding',return_value=[]),\
                     patch.object(release_readiness,'git_result',side_effect=git):
                    r=release_readiness.evaluate(root=root,wheel=root/'x.whl',manifest_path=manifest,
                        archive_path=root/'x.tar',checksums=root/'checksums',team_trial_plan=plan)
                self.assertEqual('ready_for_human_release' if version=='0.17.0' else 'blocked',r['status'])
                self.assertFalse(r['automatic_release_authorized'])

    def test_unknown_domains_and_invalid_prediction_budget_cannot_pass_even_if_rehashed(self):
        for failure in ('domains','negative_domain','terms','negative_bytes','negative_probes','boolean_limit'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as d:
                root=Path(d);plan,proof,q=self.fixture(root)
                if failure=='domains':q['domain_counts']={f'invented-{i}':2 for i in range(6)}
                elif failure=='negative_domain':q['domain_counts']['auth/transaction']=-1
                else:
                    arm=json.loads((root/'candidate.json').read_text());row=arm['cases']['synthetic-0']
                    ref=row['report'];report=json.loads((root/ref['path']).read_text())
                    key,value={'terms':('max_terms',13),'negative_bytes':('inspected_bytes',-1),
                        'negative_probes':('total_search_probes',-1),'boolean_limit':('max_files',True)}[failure]
                    report['budget'][key]=value;row['report']=self.write(ref['path'],report)
                    proof['candidate_manifest']=self.write('candidate.json',arm)
                    q['candidate_manifest_sha256']=proof['candidate_manifest']['sha256']
                self.reseal(plan,proof,q)
                self.assertEqual('blocked',validate_quality(root,plan)['status'])
