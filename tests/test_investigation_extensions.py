import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from evaluation.investigation_arms import BoundReader, compare_arms
from evaluation.investigation_extensions import load_extensions, extension_rows, validate_result_provenance
from evaluation.investigation_readiness import git
from evaluation.review_consumption import consume_reviews
from tests import test_review_consumption as review_fixtures
from tests import test_investigation_quality as arm_fixtures


def write(root, name, value):
    path = root / name
    path.write_text(json.dumps(value))
    return {'path': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


class InvestigationExtensionsTest(unittest.TestCase):
    def fixture(self, root):
        repo, case, label = review_fixtures.ReviewConsumptionTest().label_fixture(root)
        raw = {'schema_version': 'cirrodata.localization-input/v1', 'case_id': case['case_id'],
               'description': 'Synthetic historical fixture, never a real issue.',
               'source_policy': {'historical_patch_available': False, 'labels_available': False}}
        source = write(root, 'input.json', raw)
        case['input_sha256'] = source['sha256']
        label['input_sha256'] = source['sha256']
        label.pop('human_approval')
        inventory = {'format': 'investigation-extension-inventory/v1',
            'classification': 'historical_development_not_held_out',
            'cases': [{'case_id': case['case_id'], 'baseline_commit': case['baseline_commit'], 'input': source}]}
        return repo, case, label, inventory

    def test_registration_preserves_raw_identity_but_adds_no_review_or_domain(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo, case, _, inventory = self.fixture(root)
            ref = write(root, 'inventory.json', inventory)
            cases = load_extensions(BoundReader(root), ref, {}, {case['baseline_commit']: repo})
            self.assertEqual(case, cases[case['case_id']])
            row = extension_rows(cases, None, {})[0]
            self.assertFalse(row['independent_review'])
            self.assertIsNone(row['structured_label'])
            self.assertIsNone(row['provisional_primary_domain'])
            self.assertEqual('extension_review_required', row['consumption_status'])

    def test_cannot_replace_original_or_duplicate_extension_or_claim_held_out(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo, case, _, inventory = self.fixture(root)
            for mutation in ('replace', 'duplicate', 'held_out', 'smuggle_domain'):
                data = copy.deepcopy(inventory)
                if mutation == 'duplicate': data['cases'] *= 2
                if mutation == 'held_out': data['classification'] = 'held_out'
                if mutation == 'smuggle_domain': data['cases'][0]['domain'] = 'auth/transaction'
                ref = write(root, 'inventory.json', data)
                with self.assertRaises(ValueError):
                    load_extensions(BoundReader(root), ref, {case['case_id']: case} if mutation == 'replace' else {},
                                    {case['baseline_commit']: repo})

    def test_wrong_input_identity_policy_hash_or_dirty_baseline_fail_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo, case, _, inventory = self.fixture(root)
            original = json.loads((root / 'input.json').read_bytes())
            for mutation in ('identity', 'policy', 'boolean_type', 'hash', 'dirty', 'unknown_baseline'):
                value, data = copy.deepcopy(original), copy.deepcopy(inventory)
                if mutation == 'identity': value['case_id'] = 'different'
                if mutation == 'policy': value['source_policy']['labels_available'] = True
                if mutation == 'boolean_type': value['source_policy']['labels_available'] = 0
                data['cases'][0]['input'] = write(root, 'input.json', value)
                if mutation == 'hash': data['cases'][0]['input']['sha256'] = '0'*64
                if mutation == 'unknown_baseline': data['cases'][0]['baseline_commit'] = 'f'*40
                if mutation == 'dirty': (repo / 'new-file').write_text('untracked fixture')
                ref = write(root, 'inventory.json', data)
                with self.assertRaises(ValueError):
                    load_extensions(BoundReader(root), ref, {}, {case['baseline_commit']: repo})
                if mutation == 'dirty': (repo / 'new-file').unlink()

    def test_source_approval_without_independent_case_decision_does_not_admit(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo, case, label, _ = self.fixture(Path(temporary))
            state = {'case_reviews': {}, 'labels': {case['case_id']: label}, 'unresolved_by_case': {}}
            row = extension_rows({case['case_id']: case}, state, {case['baseline_commit']: repo})[0]
            self.assertIsNone(row['structured_label'])
            self.assertFalse(row['independent_review'])

    def test_verified_case_and_source_facts_reuse_without_inventing_coverage(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo, case, label, _ = self.fixture(Path(temporary))
            reviewed = {**case, 'decision': 'supports_responsibility_draft', 'reviewer': 'synthetic-independent'}
            state = {'case_reviews': {case['case_id']: reviewed}, 'labels': {case['case_id']: label},
                     'unresolved_by_case': {case['case_id']: ['unknown-coverage']}}
            row = extension_rows({case['case_id']: case}, state, {case['baseline_commit']: repo})[0]
            self.assertTrue(row['independent_review'])
            self.assertEqual(label['responsibility_groups'], row['structured_label']['responsibility_groups'])
            self.assertIsNone(row['provisional_primary_domain'])
            self.assertEqual(['unknown-coverage'], row['unknown_review_delta_items'])
            self.assertNotIn('coverage', row)
            state['case_reviews'][case['case_id']]['input_sha256'] = '0'*64
            with self.assertRaisesRegex(ValueError, 'identity drift'):
                extension_rows({case['case_id']: case}, state, {case['baseline_commit']: repo})

    def test_inventory_alone_does_not_change_old_summary_decisions_or_quality(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            packet, summary = review_fixtures.ReviewConsumptionTest().snapshot(root)
            repo, case, _, inventory = self.fixture(packet)
            ref = write(packet, 'extensions.json', inventory)
            sha = hashlib.sha256(summary.read_bytes()).hexdigest()
            old = consume_reviews(packet, summary, sha)
            new = consume_reviews(packet, summary, sha, extension_inventory_ref=ref,
                                  repositories={case['baseline_commit']: repo})
            self.assertEqual(old['cases'], new['cases'][:-1])
            self.assertEqual(old['independent_responses'], new['independent_responses'])
            self.assertEqual(17, new['extension_inventory']['original_case_denominator'])
            self.assertFalse(new['quality_metrics_calculated'] or new['automatic_mutation_authorized'])
            self.assertEqual([], new['allowed_files'])

    def result_fixture(self, root):
        cases, refs, save = arm_fixtures.InvestigationQualityTest().fixtures(root)
        manifest = json.loads((root / 'candidate.json').read_bytes())
        attempt = manifest['cases']['case']
        result = {'outcome': 'report_produced', 'control_commit': attempt['control_commit'],
            'baseline_commit': cases['case']['baseline_commit'], 'input_sha256': cases['case']['input_sha256'],
            'contract_sha256': attempt['contract']['sha256'], 'report_sha256': attempt['report']['sha256'],
            'control_worktree_clean': True, 'counterfactual_replay_generated_today': True,
            'labels_consumed': False, 'runtime_executed': False, 'held_out_claim': False}
        return cases, refs, save, manifest, result

    def test_result_provenance_must_be_exact_label_blind_and_clean(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cases, _, _, manifest, result = self.result_fixture(root)
            ref = manifest['cases']['case']
            validate_result_provenance(result, ref, cases['case'])
            for key in result:
                wrong = copy.deepcopy(result)
                wrong[key] = not result[key] if type(result[key]) is bool else 'wrong'
                with self.assertRaises(ValueError):
                    validate_result_provenance(wrong, ref, cases['case'])

    def test_result_provenance_requires_v2_registration_and_original_inventory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cases, refs, save, manifest, result = self.result_fixture(root)
            attempt = manifest['cases']['case']
            attempt['result'] = save('result.json', result)
            inventory = json.loads((root / 'inventory.json').read_bytes())
            inventory['files'].append(attempt['result'])
            attempt['provenance'] = {'kind': 'historical_extension_result', 'inventory': save('extension-inventory.json', inventory)}
            for arm in ('baseline', 'candidate'):
                value = copy.deepcopy(manifest)
                value['format'], value['arm'] = 'investigation-evaluation-arm/v2', arm
                refs[0 if arm == 'baseline' else 1] = save(arm + '.json', value)
            with self.assertRaisesRegex(ValueError, 'explicitly registered'):
                compare_arms(BoundReader(root), *refs, cases)
            cases['case']['registration_scope'] = 'historical_development_not_held_out'
            actual = compare_arms(BoundReader(root), *refs, cases)
            self.assertEqual([], actual['case']['comparison_gaps'])
            inventory['files'] = [r for r in inventory['files'] if r['path'] != 'result.json']
            manifest['cases']['case']['provenance']['inventory'] = save('incomplete-inventory.json', inventory)
            manifest.update(format='investigation-evaluation-arm/v2', arm='candidate')
            refs[1] = save('candidate.json', manifest)
            with self.assertRaisesRegex(ValueError, 'original inventory'):
                compare_arms(BoundReader(root), *refs, cases)
