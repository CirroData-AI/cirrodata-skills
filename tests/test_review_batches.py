import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from evaluation.investigation_arms import BoundReader
from evaluation.investigation_readiness import git
from evaluation.review_batches import (FLAGS, consume_batch, make_batch, payload_digest,
                                       receipt_decisions, source_facts, render_batch)
from evaluation.review_consumption import consume_reviews
from evaluation.operators.accept_v018_filled_delta import parse_confirmations
from tests import test_review_consumption as review_fixtures


def write(root, name, value):
    path = root / name
    path.write_text(json.dumps(value))
    return {'path': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


class ReviewBatchesTest(unittest.TestCase):
    def fixture(self, root):
        repo, case, label = review_fixtures.ReviewConsumptionTest().label_fixture(root)
        repos = {case['baseline_commit']: repo}
        base = write(root, 'base.json', {'format': 'investigation-structured-labels/v1',
            'summary_sha256': 'b'*64, 'cases': [label]})
        proposal = {k: copy.deepcopy(v) for k, v in label.items() if k != 'human_approval'}
        # An actual baseline file not previously labeled: newly reviewed context.
        path = 'test/DecimalTest.cpp'
        proposal['relevant_context_paths'].append(path)
        proposal['source_blobs'][path] = git(repo, 'rev-parse', case['baseline_commit'] + ':' + path).decode().strip()
        target = write(root, 'proposal.json', proposal)
        batch = make_batch(BoundReader(root), [base], [target], repos)
        frozen = write(root, 'batch.json', batch)
        return repos, label, base, target, batch, frozen

    def receipt(self, batch, choices=None):
        return {'format': 'review-delta-receipt/v1', 'batch_sha256': batch['batch_sha256'],
            'reviewer': 'independent', 'source': 'explicit_human_response',
            'independence': dict.fromkeys(FLAGS, False),
            'decisions': choices if choices is not None else {r['item_id']: 'approve' for r in batch['changes']}}

    def test_new_context_reviews_only_one_fact_and_does_not_reask_responsibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            repos, label, base, target, batch, frozen = self.fixture(Path(tmp))
            self.assertEqual(1, len(batch['changes']))
            change = batch['changes'][0]
            self.assertIsNone(change['before'])
            self.assertEqual('context', change['after']['field'])
            self.assertEqual('test/DecimalTest.cpp', change['after']['path'])
            state = consume_batch(BoundReader(tmp), frozen, repos)
            self.assertEqual([], state['approved_items'])
            self.assertEqual([change['item_id']], state['unknown_items'])
            self.assertEqual(label['responsibility_groups'], state['labels']['example']['responsibility_groups'])
            self.assertNotIn('test/DecimalTest.cpp', state['labels']['example']['source_blobs'])
            self.assertTrue(state['prior_approvals_preserved'])
            self.assertFalse(state['quality_metrics_calculated'] or state['automatic_mutation_authorized'])
            self.assertEqual([], state['allowed_files'])
            display = render_batch(batch)
            self.assertIn('不需要人工复制', display)
            self.assertIn('test/DecimalTest.cpp', display)
            self.assertNotIn('src/Decimal.cpp', display)

    def test_one_receipt_accepts_frozen_batch_without_copying_each_payload_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, base, target, batch, frozen = self.fixture(root)
            receipt = write(root, 'receipt.json', self.receipt(batch))
            state = consume_batch(BoundReader(root), frozen, repos, receipt)
            self.assertEqual([], state['unknown_items'])
            self.assertIn('test/DecimalTest.cpp', state['labels']['example']['relevant_context_paths'])
            role_id = next(k for k, v in source_facts(label).items() if v['field'] == 'responsibilities')
            self.assertEqual('legacy_exact_approval', state['fact_approval_provenance'][role_id][0]['kind'])
            self.assertEqual(label['human_approval']['approved_payload_sha256'],
                             state['fact_approval_provenance'][role_id][0]['approved_payload_sha256'])

    def test_rerun_or_control_commit_not_a_truth_change_and_unchanged_facts_need_no_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, base, target, _, _ = self.fixture(root)
            same = write(root, 'same.json', {k: v for k, v in label.items() if k != 'human_approval'})
            batch = make_batch(BoundReader(root), [base], [same], repos)
            self.assertEqual([], batch['changes'])
            frozen = write(root, 'unchanged-batch.json', batch)
            state = consume_batch(BoundReader(root), frozen, repos)
            self.assertEqual([], state['unknown_items'])
            self.assertFalse(state['quality_metrics_calculated'])
            # No run/control/report hash is a subject field.
            self.assertTrue(all(set(r['subject']) == {'case_id', 'baseline_commit', 'input_sha256'}
                                for r in source_facts(label).values()))

    def test_unapproved_reclassification_preserves_old_fact_and_rejection_does_not_erase_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, base, _, _, _ = self.fixture(root)
            proposal = {k: copy.deepcopy(v) for k, v in label.items() if k != 'human_approval'}
            proposal['unrelated_paths'].remove('src/Noise.cpp')
            proposal['relevant_context_paths'].append('src/Noise.cpp')
            target = write(root, 'reclassify.json', proposal)
            batch = make_batch(BoundReader(root), [base], [target], repos)
            self.assertEqual(1, len(batch['changes']))
            frozen = write(root, 'reclassification.json', batch)
            unknown = consume_batch(BoundReader(root), frozen, repos)
            self.assertIn('src/Noise.cpp', unknown['labels']['example']['unrelated_paths'])
            receipt = write(root, 'reject.json', self.receipt(batch, {batch['changes'][0]['item_id']: 'reject'}))
            rejected = consume_batch(BoundReader(root), frozen, repos, receipt)
            self.assertIn('src/Noise.cpp', rejected['labels']['example']['unrelated_paths'])
            self.assertEqual([], rejected['unknown_items'])

    def test_wrong_batch_human_identity_or_independence_cannot_be_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, _, _, batch, _ = self.fixture(Path(tmp))
            for field, value in (('batch_sha256', '0'*64), ('reviewer', ''), ('source', 'agent_draft'),
                                 ('independence', dict.fromkeys(FLAGS, True)),
                                 ('decisions', {'not-an-item': 'approve'})):
                with self.subTest(field=field):
                    receipt = self.receipt(batch)
                    receipt[field] = value
                    with self.assertRaises(ValueError):
                        receipt_decisions(receipt, batch)

    def test_rehashed_batch_still_cannot_hide_a_change_or_expand_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, _, _, _, batch, _ = self.fixture(root)
            for mutation in ('drop', 'permission', 'value'):
                changed = copy.deepcopy(batch)
                if mutation == 'drop':
                    changed['changes'] = []
                elif mutation == 'permission':
                    changed['permission_scope'] = 'editing'
                else:
                    changed['changes'][0]['after']['value']['unrelated'] = True
                changed['batch_sha256'] = payload_digest({k: v for k, v in changed.items() if k != 'batch_sha256'})
                frozen = write(root, mutation + '.json', changed)
                with self.assertRaisesRegex(ValueError, 'frozen batch'):
                    consume_batch(BoundReader(root), frozen, repos)

    def test_source_proposals_cannot_smuggle_approval_or_wrong_blob(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, base, target, _, _ = self.fixture(root)
            for mutation in ('approval', 'blob', 'duplicate'):
                proposal = json.loads((root / target['path']).read_bytes())
                if mutation == 'approval':
                    proposal['human_approval'] = label['human_approval']
                elif mutation == 'blob':
                    proposal['source_blobs']['src/Noise.cpp'] = 'c'*40
                changed = write(root, mutation + '.json', proposal)
                with self.assertRaises(ValueError):
                    make_batch(BoundReader(root), [base], [changed, changed] if mutation == 'duplicate' else [changed], repos)

    def test_coverage_is_separate_stable_facts_not_a_side_effect_of_source_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, base, target, _, _ = self.fixture(root)
            row = {k: label[k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
            row.update(domain='BE scalar/execution', problem_family='decimal',
                without_dedicated_path_rule=False, cross_layer=False, assistance='autonomous', basis='source review')
            coverage = write(root, 'coverage-proposal.json', {'format': 'review-coverage-proposals/v1', 'cases': [row]})
            batch = make_batch(BoundReader(root), [base], [target, coverage], repos)
            frozen = write(root, 'coverage-batch.json', batch)
            source_ids = {r['item_id']: 'approve' for r in batch['changes'] if r['after']['field'] == 'context'}
            receipt = write(root, 'source-only-receipt.json', self.receipt(batch, source_ids))
            state = consume_batch(BoundReader(root), frozen, repos, receipt)
            self.assertEqual({}, state['coverage'])
            self.assertEqual(6, len(state['unknown_items']))
            self.assertIn('test/DecimalTest.cpp', state['labels']['example']['relevant_context_paths'])

    def test_partial_coverage_confirmation_does_not_force_resigning_or_approving_other_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, _, base, _, _, _ = self.fixture(root)
            identity = json.loads((root / 'proposal.json').read_bytes())
            identity = {k: identity[k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
            proposal = write(root, 'one-field.json', {'format': 'review-partial-coverage-proposals/v1',
                'facts': [{**identity, 'field': 'assistance', 'value': 'autonomous'}]})
            batch = make_batch(BoundReader(root), [base], [proposal], repos)
            self.assertEqual(1, len(batch['changes']))
            self.assertEqual('coverage:assistance', batch['changes'][0]['after']['field'])
            frozen = write(root, 'one-field-batch.json', batch)
            human = root / 'human.txt'
            human.write_text('Synthetic explicit assistance-only confirmation')
            receipt_data = self.receipt(batch)
            receipt_data['response'] = {'path': human.name, 'sha256': hashlib.sha256(human.read_bytes()).hexdigest()}
            receipt = write(root, 'one-field-receipt.json', receipt_data)
            state = consume_batch(BoundReader(root), frozen, repos, receipt)
            self.assertEqual({}, state['coverage'])
            self.assertEqual(1, len(state['approved_items']))
            human.write_text('changed assertion')
            with self.assertRaisesRegex(ValueError, 'hash drift'):
                consume_batch(BoundReader(root), frozen, repos, receipt)

    def test_actual_signature_parser_rejects_agent_drafts_negation_and_duplicate_claims(self):
        positive = '| case | `' + 'a'*64 + '` | 支持（源码职责）· gaotianpeng · ' + 'b'*64 + ' |'
        self.assertEqual({'case': 'b'*64}, parse_confirmations(positive)[0])
        for value in ('不支持', '暂不支持', '支持（Agent 代核未签署）'):
            with self.subTest(value=value):
                self.assertEqual({}, parse_confirmations(positive.replace('支持（源码职责）', value))[0])
        with self.assertRaisesRegex(ValueError, 'unique'):
            parse_confirmations(positive + '\n' + positive)

    def test_overlapping_partial_and_full_proposals_cannot_choose_last_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, base, _, _, _ = self.fixture(root)
            identity = {k: label[k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
            partial = write(root, 'partial.json', {'format': 'review-partial-coverage-proposals/v1',
                'facts': [{**identity, 'field': 'assistance', 'value': 'autonomous'}]})
            full = write(root, 'full.json', {'format': 'review-coverage-proposals/v1', 'cases': [{**identity,
                'domain': 'BE scalar/execution', 'problem_family': 'decimal', 'without_dedicated_path_rule': False,
                'cross_layer': False, 'assistance': 'assisted', 'basis': 'contradictory fixture'}]})
            for order in ([partial, full], [full, partial]):
                with self.subTest(order=order), self.assertRaisesRegex(ValueError, 'overlapping|duplicate'):
                    make_batch(BoundReader(root), [base], order, repos)

    def test_approved_batch_can_be_the_next_base_without_resigning_any_old_fact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, _, _, target, batch, frozen = self.fixture(root)
            receipt = write(root, 'receipt.json', self.receipt(batch))
            anchor = write(root, 'approved-anchor.json', {'format': 'review-delta-anchor/v1',
                'batch': frozen, 'receipt': receipt})
            next_batch = make_batch(BoundReader(root), [anchor], [target], repos)
            self.assertEqual([], next_batch['changes'])
            next_ref = write(root, 'next-batch.json', next_batch)
            state = consume_batch(BoundReader(root), next_ref, repos)
            self.assertEqual([], state['unknown_items'])
            self.assertIn('test/DecimalTest.cpp', state['labels']['example']['relevant_context_paths'])
            # The receipt is still verified; it is not replaced by an agent's
            # claim that a derived snapshot was approved.
            (root / 'receipt.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'hash drift'):
                consume_batch(BoundReader(root), next_ref, repos)

    def test_changed_input_is_not_covered_by_an_old_case_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, base, target, _, _ = self.fixture(root)
            changed = json.loads((root / target['path']).read_bytes())
            changed['input_sha256'] = 'd'*64
            target = write(root, 'changed-input.json', changed)
            batch = make_batch(BoundReader(root), [base], [target], repos)
            frozen = write(root, 'changed-input-batch.json', batch)
            state = consume_batch(BoundReader(root), frozen, repos)
            self.assertEqual(label['input_sha256'], state['labels']['example']['input_sha256'])
            self.assertTrue(state['unknown_items'])
            receipt = write(root, 'changed-input-receipt.json', self.receipt(batch))
            with self.assertRaisesRegex(ValueError, 'evaluated separately'):
                consume_batch(BoundReader(root), frozen, repos, receipt)

    def test_core_review_consumer_keeps_prior_label_and_marks_only_new_judgment_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repos, label, _, _, batch, frozen = self.fixture(root)
            case = {k: label[k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
            case['provisional_primary_domain'] = 'BE scalar/execution'
            packet = write(root, 'review-packet.json', {'cases': [case]})
            raw_path = root / 'human.md'
            raw_path.write_text('Synthetic explicit independent response')
            record = write(root, 'review.json', {'case_id': 'example',
                'decision': 'supports_responsibility_draft', 'reviewer': 'reviewer',
                'packet_sha256': packet['sha256']})
            row = {'case_id': 'example', 'decision': 'supports_responsibility_draft',
                'reviewer': 'reviewer', 'independent_review': True,
                'record': record['path'], 'sha256': record['sha256']}
            prior = write(root, 'prior.json', {'records': [row]})
            attestation = write(root, 'independent.json', {**dict.fromkeys(FLAGS, False),
                'prior_summary': prior['path'], 'prior_summary_sha256': prior['sha256'],
                'affected_case_ids': ['example'], 'reviewer': 'reviewer',
                'independence_attested': True, 'packet_sha256': packet['sha256']})
            summary = write(root, 'summary.json', {
                'record_type': 'responsibility_review_submission_effective_summary',
                'approval_authorizes_editing': False, 'approval_authorizes_release': False,
                'packet_sha256': packet['sha256'], 'source_submission': 'human.md',
                'source_submission_sha256': hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                'supersedes_summary': prior['path'], 'supersedes_summary_sha256': prior['sha256'],
                'independence_attestations': [attestation], 'records': [row]})
            report = consume_reviews(root, root / 'summary.json', summary['sha256'],
                                     repositories=repos, review_batch_ref=frozen)
            self.assertEqual(1, report['structured_labels_verified'])
            self.assertEqual(1, report['independent_responses'])
            self.assertEqual(1, len(report['cases'][0]['unknown_review_delta_items']))
            self.assertNotIn('approved_payload_sha256', report['cases'][0]['structured_label'])
            self.assertEqual('structured_label_verified', report['cases'][0]['consumption_status'])
            self.assertFalse(report['quality_metrics_calculated'] or report['automatic_mutation_authorized'])
            receipt = write(root, 'receipt.json', self.receipt(batch))
            confirmed = consume_reviews(root, root / 'summary.json', summary['sha256'],
                repositories=repos, review_batch_ref=frozen, review_receipt_ref=receipt)
            self.assertEqual([], confirmed['cases'][0]['unknown_review_delta_items'])
            self.assertIn('test/DecimalTest.cpp', confirmed['cases'][0]['structured_label']['relevant_context_paths'])
            # A changed case conclusion is its own delta, not a side effect of
            # classifying context. Pending disagreement does not revoke truth.
            case_proposal = write(root, 'case-proposal.json', {'format': 'review-case-proposals/v1',
                'cases': [{**{k: label[k] for k in ('case_id', 'baseline_commit', 'input_sha256')},
                           'decision': 'evidence_insufficient'}]})
            changed_batch = make_batch(BoundReader(root), batch['base_approvals'], [case_proposal], repos)
            changed_ref = write(root, 'changed-case-batch.json', changed_batch)
            waiting = consume_reviews(root, root / 'summary.json', summary['sha256'],
                repositories=repos, review_batch_ref=changed_ref)
            self.assertEqual('supports_responsibility_draft', waiting['cases'][0]['decision'])
            case_receipt = write(root, 'case-receipt.json', self.receipt(changed_batch))
            revised = consume_reviews(root, root / 'summary.json', summary['sha256'],
                repositories=repos, review_batch_ref=changed_ref, review_receipt_ref=case_receipt)
            self.assertEqual('evidence_insufficient', revised['cases'][0]['decision'])
            self.assertIsNone(revised['cases'][0]['structured_label'])
            self.assertEqual('supports_responsibility_draft', revised['cases'][0]['prior_review_preserved']['decision'])
            self.assertEqual(label, json.loads((root / 'base.json').read_bytes())['cases'][0])


if __name__ == '__main__':
    unittest.main()
