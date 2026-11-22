"""Receive actual human exports without changing frozen scores or granting authority."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from evaluation.context_review_return import validate_return, validate_reviewed_at_utc
from evaluation.independent_trial import save, utc, operator_record
from evaluation.investigation_arms import BoundReader
from evaluation.review_batches import FLAGS


def consume(root, request_ref, result_ref):
    reader = BoundReader(root)
    request = reader.read(request_ref)
    if result_ref is None:
        return {'status': 'pending_actual_independent_response', 'request': request_ref,
                'release_ready': False, 'required_test_authority': False}
    result = reader.read(result_ref)
    response = reader.read(result['human_response'], raw=True)
    if not response.strip():
        raise ValueError('nonempty actual human response required')
    if request.get('format') == 'investigation-context-review-request/v1':
        judgments = validate_return(request, request_ref['sha256'], result)
        input_ref = {**request['input'], 'path': str(Path(request_ref['path']).parent / request['input']['path'])}
        reader.read(input_ref, raw=True)
        report = reader.read(request['frozen_prediction'])
        predicted = {r['path']: r['blob_id'] for r in report['files']}
        if any(predicted.get(r['path']) != r['blob_id'] for r in request['items']):
            raise ValueError('context is absent from the exact frozen report')
    else:
        if request.get('format') not in ('h1-followup-evidence-review-request/v1',
                                          'f345-independent-followup-review-request/v1'):
            raise ValueError('unsupported independent review request')
        required = {'format', 'request_sha256', 'reviewer', 'source', 'independence',
            'reviewed_at_utc', 'candidate_commit', 'case_id', 'baseline_commit', 'fragment',
            'source_evidence', 'human_response', 'judgments'}
        if (set(result) != required or result['format'] != 'followup-evidence-review-return/v1'
                or result['request_sha256'] != request_ref['sha256']
                or result['source'] != 'explicit_human_response'
                or not isinstance(result['reviewer'], str) or not 1 <= len(result['reviewer'].strip()) <= 128
                or not isinstance(result['independence'], dict) or set(result['independence']) != set(FLAGS)
                or any(result['independence'][k] is not False for k in FLAGS)
                or any(result[k] != request[k] for k in ('candidate_commit', 'case_id', 'baseline_commit', 'fragment'))
                or result['source_evidence'] != request['source']):
            raise ValueError('actual independent followup export with exact bindings required')
        validate_reviewed_at_utc(result['reviewed_at_utc'])
        fragment = reader.read(request['fragment'])
        if (fragment['baseline_commit'] != request['baseline_commit']
                or not any(all(f[k] == request['source'][k] for k in ('path', 'blob_id', 'excerpt_sha256'))
                           for f in fragment['fragments'])):
            raise ValueError('followup source/fragment binding drift')
        judgments = result['judgments']
        if (not isinstance(judgments, dict) or set(judgments) != {'context', 'written_evidence', 'defect_coverage'}
                or any(not isinstance(v, dict) or set(v) != {'conclusion', 'reason'}
                       or not isinstance(v['reason'], str) or not 1 <= len(v['reason'].strip()) <= 4000
                       for v in judgments.values())
                or judgments['context']['conclusion'] not in ('relevant', 'unrelated', 'insufficient')
                or any(judgments[k]['conclusion'] not in ('supports', 'refutes', 'insufficient')
                       for k in ('written_evidence', 'defect_coverage'))):
            raise ValueError('explicit, separate context/evidence/coverage judgments required')
    reader.verify()
    return {'format': 'independent-evidence-intake/v1', 'status': 'actual_response_validated',
        'request': request_ref, 'result': result_ref, 'reviewer': result['reviewer'],
        'judgments': judgments, 'identity_basis': 'explicit human export, not cryptographic identity verification',
        'quality_promotion': 'requires separately bound whole-cohort consumption',
        'prediction_or_historical_score_changed': False, 'first_pass_backfilled': False,
        'required_test_authority': False, 'release_ready': False}


def noise_update(root, returns):
    """Append a current-development noise result; original archives remain immutable."""
    root = Path(root)
    base = json.loads((root / 'evaluation/f1-cross-file-20261117/comparison.json').read_text())
    metrics = dict(base['first_pass']); seen = set(); applied = []
    for request_ref, result_ref in returns:
        consumed = consume(root, request_ref, result_ref)
        if consumed['status'] != 'actual_response_validated':
            continue
        reader = BoundReader(root); req = reader.read(request_ref); result = reader.read(result_ref)
        if req.get('format') != 'investigation-context-review-request/v1':
            raise ValueError('only initial context classifications may change initial noise')
        cid = req['case_id']; row = next(r for r in base['cases'] if r['case_id'] == cid)
        reader.read(req['frozen_prediction'])
        for item in result['items']:
            key = (cid, item['path'], item['blob_id'])
            if key in seen or item['path'] not in row['candidate_unknown_context']:
                raise ValueError('only unique previously unclassified current contexts may be updated')
            seen.add(key)
            # P2 and F345 retained exactly these initial contexts; prove it again.
            current = None
            for archive in ('f1-cross-file-20261117', 'p2-catalog-efficiency-20261117', 'f345-navigation-20261117'):
                file = root / 'evaluation' / archive / 'checks/indexes-replay/replay/reports' / (cid + '.report.json')
                report = json.loads(file.read_bytes())
                if current is not None and report['files'] != current:
                    raise ValueError('current arm contexts changed; perform a full rescore')
                current = report['files']
                if not any(f['path'] == item['path'] and f['blob_id'] == item['blob_id'] for f in current):
                    raise ValueError('classification blob is not the current context blob')
            old = root / 'evaluation/h1-unbound-helper-20261117/checks/indexes-replay/replay/reports' / (cid + '.report.json')
            if any(f['path'] == item['path'] for f in json.loads(old.read_bytes())['files']):
                raise ValueError('historical compared arm also contains this item; full paired rescore required')
            if item['classification'] != 'insufficient':
                metrics['unclassified_context_count'] -= 1
                metrics['known_unrelated'] += item['classification'] == 'unrelated'
            applied.append({'case_id': cid, **item, 'receipt': consumed})
        reader.verify()
    count = metrics['context_count']
    metrics['noise_lower'] = metrics['known_unrelated'] / count
    metrics['noise_upper'] = (metrics['known_unrelated'] + metrics['unclassified_context_count']) / count
    return {'format': 'independent-current-noise-update/v1', 'status': 'actual_returns_applied' if applied else 'pending',
        'first_pass': metrics, 'applied': applied,
        'equal_current_arms': ['F1', 'P2', 'F345'], 'H1_contexts_not_affected': True,
        'historical_0d6317b_and_4b13e25': 'whole-cohort facts consumption still required; not rescored here',
        'responsibility_or_necessary_tests_changed': False, 'frozen_files_overwritten': False,
        'formal_quality_proof': False, 'release_ready': False}


def consume_trial(root, packet_ref, trial_directory):
    """Check returned files in place, without executing a copied foreign session."""
    reader = BoundReader(root)
    binding = reader.read(packet_ref)
    prefix = Path(trial_directory)
    if (prefix.is_absolute() or '..' in prefix.parts
            or (reader.root / prefix).is_symlink()
            or not (reader.root / prefix).resolve().is_relative_to(reader.root)):
        raise ValueError('trial return must be a relative directory inside the evaluation root')
    import hashlib
    def read(name, raw=False):
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts or '\\' in str(relative):
            raise ValueError('trial artifact path escape')
        path = prefix / relative
        file = reader.root / path
        if (file.is_symlink() or not file.resolve().is_relative_to((reader.root / prefix).resolve())
                or not file.is_file() or file.stat().st_size > 4194304):
            raise ValueError('bounded in-trial artifact required')
        # Establish and recheck a local reference; the frozen packet/command chain
        # supplies the authoritative expected values below.
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        return reader.read({'path': str(path), 'sha256': digest}, raw=raw)
    result = read('export.json')
    if (result['format'] != 'independent-local-use-result/v1'
            or result['packet_sha256'] != packet_ref['sha256']
            or result['candidate_commit'] != binding['candidate_commit']
            or result['wheel_sha256'] != binding['wheel_sha256']
            or result['release_ready'] is not False or result['formal_quality_approved'] is not False
            or result['first_pass_backfilled'] is not False or result['runtime_Doris'] is not False):
        raise ValueError('exact independent trial packet/artifact binding required')
    declared = operator_record(read('operator.json'))
    if declared != result['operator_declaration'] or read('reflection.json') != result['reflection']:
        raise ValueError('trial operator/reflection export drift')
    reflection = result['reflection']
    if (reflection['operator'] != declared['name'] or type(reflection['human_minutes']) not in (int, float)
            or not 0 <= reflection['human_minutes'] <= 480
            or reflection['conclusion'] not in ('supported', 'insufficient', 'baseline_not_applicable', 'blocked')
            or reflection['usefulness'] not in ('useful', 'not_useful', 'inconclusive')
            or any(not isinstance(reflection[k], str) or not reflection[k].strip()
                   for k in ('supported', 'counterevidence', 'competing_explanations', 'stop_reason'))):
        raise ValueError('actual operator reflection and costs required')
    utc(reflection['finished_at_utc'])
    task = next((r for r in binding['tasks'] if r['case_id'] == result['case_id']), None)
    if task is None:
        raise ValueError('only the three fixed trial cases may be received')
    previous = None
    records = result['commands']
    for number, record in enumerate(records, 1):
        name = f'commands/{number:04d}.json'
        if read(name) != record or record['sequence'] != number or record['parent_sha256'] != previous:
            raise ValueError('trial command sequence/parent drift')
        previous = hashlib.sha256(read(name, raw=True)).hexdigest()
        for field in ('stdout', 'stderr'):
            raw = read(record[field]['path'], raw=True)
            if hashlib.sha256(raw).hexdigest() != record[field]['sha256']:
                raise ValueError('trial command output drift')
    if not records or records[-1]['operation'] != 'status' or records[-1]['returncode'] != 0:
        raise ValueError('completed read-only status is required for trial export')
    if json.loads(read(records[-1]['stdout']['path'], raw=True)) != result['final_status']:
        raise ValueError('final status differs from actual CLI output')
    if result['final_status']['pending'] is not None:
        raise ValueError('unresolved action cannot be considered a completed use trial')
    if result['final_status'].get('allowed_files') or result['final_status'].get('automatic_mutation_authorized'):
        raise ValueError('independent use evidence must stay read-only')
    initial = read('workspace/inputs/' + task['case_id'] + '/source-report.json')
    initial_raw = read('workspace/inputs/' + task['case_id'] + '/source-report.json', raw=True)
    if (hashlib.sha256(initial_raw).hexdigest() != result['source_report_sha256']
            or initial['baseline_commit'] != task['baseline'] or initial['run_id'] != task['case_id']
            or any(initial['budget'][k] != v for k, v in binding['first_pass_limits'].items())):
        raise ValueError('trial initial input/budget binding drift')
    initial_commands = [r for r in records if r['operation'] == 'initial-investigation' and r['returncode'] == 0]
    if (len(initial_commands) != 1
            or json.loads(read(initial_commands[0]['stdout']['path'], raw=True)) != initial):
        raise ValueError('initial report differs from the actual CLI output')
    submitted_input = read('workspace/inputs/' + task['case_id'] + '/' + Path(task['input']).name, raw=True)
    if hashlib.sha256(submitted_input).hexdigest() != task['input_sha256']:
        raise ValueError('trial input differs from frozen input')
    attempts = sum(r['operation'] == 'read' for r in records)
    fragments = result['final_status']['fragment_resume']
    if (attempts > binding['fragment_attempts_max']
            or result['costs']['fragment_attempts_including_failed'] != attempts
            or result['costs']['fragment_git_bytes'] != fragments['charged_read_bytes']
            or result['costs']['fragment_cache_bytes'] != fragments['charged_cache_read_bytes']):
        raise ValueError('trial attempts/read cost drift')
    reader.verify()
    return {'format': 'independent-use-intake/v1', 'status': 'actual_use_export_validated_pending_usefulness_review',
        'packet': packet_ref, 'candidate_commit': result['candidate_commit'], 'case_id': task['case_id'],
        'operator': declared['name'], 'reflection': result['reflection'], 'costs': result['costs'],
        'identity_basis': 'explicit human declaration, not cryptographic identity verification',
        'formal_quality_approved': False, 'required_test_authority': False, 'release_ready': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--request', help='repository-relative path=SHA256')
    p.add_argument('--result', help='repository-relative path=SHA256 of the actual export')
    p.add_argument('--packet', help='repository-relative path=SHA256 of the E5 packet')
    p.add_argument('--trial-directory', help='repository-relative returned trial directory')
    p.add_argument('--noise-returns', help='repository-relative path=SHA256 of request/result reference pairs')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    def ref(value):
        path, digest = value.rsplit('=', 1)
        return {'path': path, 'sha256': digest}
    if a.noise_returns:
        if a.request or a.result or a.packet or a.trial_directory:
            p.error('noise update uses only --noise-returns')
        reader = BoundReader(a.root)
        pairs = reader.read(ref(a.noise_returns))
        if not isinstance(pairs, list) or not 1 <= len(pairs) <= 2 or any(set(r) != {'request', 'result'} for r in pairs):
            raise ValueError('one or two actual context request/result pairs required')
        result = noise_update(a.root, [(r['request'], r['result']) for r in pairs])
        reader.verify()
    elif a.trial_directory:
        if not a.packet or a.request or a.result:
            p.error('trial intake requires --packet and --trial-directory only')
        result = consume_trial(a.root, ref(a.packet), a.trial_directory)
    else:
        if not a.request or a.packet:
            p.error('review intake requires --request and optional --result')
        result = consume(a.root, ref(a.request), ref(a.result) if a.result else None)
    save(a.output, result)


if __name__ == '__main__':
    main()
