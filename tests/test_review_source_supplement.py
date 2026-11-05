import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from evaluation.review_source_supplement import ExactSource, build_supplement
from evaluation.review_consumption import consume_reviews, payload_digest


class SourceSupplementTest(unittest.TestCase):
    def test_actual_returned_form_and_pending_roles_preserve_limits_and_count_discrepancy(self):
        root = Path(__file__).resolve().parents[1]/'evaluation/global-investigation-labels-v4'
        sub = root/'review-submissions'
        intake = json.loads((sub/'2026-11-05-gaotianpeng-source-chains-intake.json').read_bytes())
        draft = json.loads((sub/'2026-11-05-source-roles-pending-v1.json').read_bytes())
        original = root/intake['submission']
        self.assertEqual(intake['submission_sha256'], hashlib.sha256(original.read_bytes()).hexdigest())
        self.assertEqual({'支持': 6, '证据不足': 5}, intake['actual_form_counts'])
        self.assertEqual({'supports': 7, 'evidence_insufficient': 4}, intake['claimed_message_counts'])
        self.assertEqual(88, sum(len(r['contexts_as_submitted']) for r in intake['cases']))
        self.assertEqual(6, len(draft['rows']))
        self.assertEqual(5, len(draft['evidence_insufficient_case_ids']))
        self.assertIn('community-69062-v1', draft['evidence_insufficient_case_ids'])
        self.assertFalse(draft['human_approved'] or draft['quality_metrics_calculated'])
        self.assertFalse(intake['fragment_experiment_provenance']['logs_or_source_files_attached'])
        for row in draft['rows']:
            self.assertIsNone(row['human_approval'])
            self.assertEqual(row['payload_sha256'], payload_digest(row['payload']))
            payload = row['payload']
            relevant = set(payload['relevant_context_paths'])
            necessary = set()
            for group in payload['responsibility_groups']:
                files, companions, read_only = [set(group[k]) for k in
                    ('required_files', 'required_companions', 'read_only_context')]
                self.assertFalse(files & companions or (files | companions) & read_only)
                necessary |= files | companions
                relevant |= read_only
            self.assertFalse((necessary | relevant) & set(payload['unrelated_paths']))
            self.assertEqual(necessary | relevant | set(payload['unrelated_paths']), set(payload['source_blobs']))

    def test_pending_six_case_payloads_cannot_be_consumed_as_approved_labels(self):
        root = Path(__file__).resolve().parents[1]/'evaluation/global-investigation-labels-v4'
        summary = root/'review-submissions/2026-11-05-summary-v6.json'
        sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
        for version in ('v1', 'v2'):
            draft = root/f'review-submissions/2026-11-05-source-roles-pending-{version}.json'
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, 'structured labels summary binding invalid'):
                consume_reviews(root, summary, sha(summary), structured_path=draft, structured_sha256=sha(draft))
        current = consume_reviews(root, summary, sha(summary))
        self.assertEqual(11, current['independent_responses'])
        self.assertEqual(0, current['structured_labels_verified'])
        self.assertFalse(current['quality_metrics_calculated'] or current['automatic_mutation_authorized'])

    def fixture(self, directory):
        base = Path(directory)
        repo, packet = base/'repo', base/'packet'
        repo.mkdir(); packet.mkdir()
        def git(*args):
            return subprocess.check_output(['git', '-C', str(repo), *args])
        git('init', '-q')
        (repo/'impl.cc').write_text('class Impl {};\nint work() { return 1; }\n')
        (repo/'link.cc').symlink_to('impl.cc')
        git('add', 'impl.cc', 'link.cc')
        git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '-qm', 'source')
        commit = git('rev-parse', 'HEAD').decode().strip()
        blob = git('rev-parse', 'HEAD:impl.cc').decode().strip()
        raw = b'original frozen issue\n'
        (base/'input.yaml').write_bytes(raw)
        case = {'case_id': 'case-1', 'baseline_commit': commit,
                'input_sha256': hashlib.sha256(raw).hexdigest()}
        (packet/'packet.json').write_text(json.dumps({'cases': [case]}))
        (packet/'work.json').write_text(json.dumps({'cases': [{**case,
            'structured_label_template': {**case, 'human_approval': None},
            'coverage_template': {**case, 'human_approval': None},
            'consumption_status': 'structured_label_required', 'comparison_gaps': [],
            'two_arm_context': [{'path': 'impl.cc', 'blob_id': blob}]}]}))
        (packet/'submitted.md').write_bytes(b'Actual review: evidence insufficient.\n')
        (packet/'correction.json').write_text(json.dumps({'corrected_reviewer': 'reviewer',
            'source_submission_sha256': hashlib.sha256((packet/'submitted.md').read_bytes()).hexdigest()}))
        specs = [{'case_id': 'case-1', 'context_terms': 'work',
                  'responsibilities': ['impl.cc'], 'companions': {},
                  'chain': [('impl.cc', 1, 2, 'work()', 'Static entry only.', 'entry')],
                  'limits': ['No runtime proof.'], 'questions': ['Confirm actual duties.']}]
        kwargs = dict(root=packet, work='work.json', packet='packet.json', submitted='submitted.md',
            correction='correction.json', specs=specs, repositories={commit: repo},
            frozen_inputs={'case-1': base/'input.yaml'}, output=base/'output')
        return repo, commit, blob, kwargs

    def test_complete_source_and_context_are_hash_bound_without_approval_or_permission(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, commit, blob, kwargs = self.fixture(tmp)
            result = build_supplement(**kwargs)
            self.assertEqual(1, result['case_count'])
            self.assertFalse(result['human_approved'] or result['quality_metrics_calculated'])
            self.assertEqual([], result['allowed_files'])
            self.assertEqual([], result['required_tests'])
            self.assertFalse(result['automatic_mutation_authorized'] or result['release_authorized'])
            row = result['cases'][0]
            self.assertIsNone(row['structured_label_approval'])
            self.assertIsNone(row['two_arm_context'][0]['classification'])
            asset = kwargs['output']/row['two_arm_context'][0]['asset']
            self.assertEqual((repo/'impl.cc').read_bytes(), asset.read_bytes())
            inv = json.loads((kwargs['output']/'inventory.json').read_bytes())
            for item in inv['files']:
                raw = (kwargs['output']/item['path']).read_bytes()
                self.assertEqual(item['sha256'], hashlib.sha256(raw).hexdigest())
                self.assertEqual(item['size_bytes'], len(raw))
            self.assertEqual(b'', subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']))
            with self.assertRaisesRegex(ValueError, 'new output'):
                build_supplement(**kwargs)

    def test_exact_source_rejects_dirty_checkout_wrong_blob_symlink_and_missing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, commit, blob, kwargs = self.fixture(tmp)
            reader = ExactSource(repo, commit)
            for path, expected in [('impl.cc', '0'*40), ('link.cc', None), ('absent.cc', None), ('../impl.cc', None)]:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    reader.read(path, expected)
            (repo/'impl.cc').write_text('changed\n')
            with self.assertRaisesRegex(ValueError, 'exact clean'):
                ExactSource(repo, commit)

    def test_anchor_or_context_blob_drift_fails_before_output_is_created(self):
        for kind in ('anchor', 'blob', 'input', 'reviewer_binding'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                repo, commit, blob, kwargs = self.fixture(tmp)
                if kind == 'anchor':
                    kwargs['specs'][0]['chain'][0] = ('impl.cc', 1, 2, 'NOT_PRESENT', 'Unverified.', 'entry')
                elif kind == 'blob':
                    work = kwargs['root']/'work.json'
                    data = json.loads(work.read_bytes())
                    data['cases'][0]['two_arm_context'][0]['blob_id'] = '0'*40
                    work.write_text(json.dumps(data))
                elif kind == 'input':
                    kwargs['frozen_inputs']['case-1'].write_bytes(b'drifted issue')
                else:
                    (kwargs['root']/'submitted.md').write_bytes(b'drifted review')
                with self.assertRaises(ValueError):
                    build_supplement(**kwargs)
                self.assertFalse(kwargs['output'].exists())

    def test_output_inside_source_checkout_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, commit, blob, kwargs = self.fixture(tmp)
            kwargs['output'] = repo/'evidence'
            with self.assertRaisesRegex(ValueError, 'must not mutate'):
                build_supplement(**kwargs)
            self.assertFalse(kwargs['output'].exists())


if __name__ == '__main__':
    unittest.main()
