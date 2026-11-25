"""Bind the supplied human reply and the three finished E5 exports to frozen inputs."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
from shutil import copyfile

from evaluation.independent_review_intake import consume, consume_trial, noise_update
from evaluation.independent_trial import save, sha


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXECUTION = ROOT / 'evaluation/validation-execution-20261118-v1'
F2 = ROOT / 'evaluation/f2-first-pass-differential-20261118'
REVIEWER = 'gaotianpeng'
REVIEW_DATE = '2026-11-18'
FLAGS = {
    'participated_in_localization': False,
    'participated_in_rule_changes': False,
    'prediction_rankings_viewed_before_conclusion': False,
}


def load(path):
    return json.loads(path.read_bytes())


def ref(path):
    return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}


def copy_regular(source, target):
    if source.is_symlink() or not source.is_file():
        raise ValueError(f'Expected a regular returned artifact at {source}')
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError(f'Archived result already exists at {target}')
    copyfile(source, target)


def excerpt(text, start, stop):
    return text.split(start, 1)[1].split(stop, 1)[0]


def findings(section):
    # Items can wrap in the pasted plain-text export.
    return {' '.join(match[1].split()): ' '.join(match[2].split()) for match in
            re.finditer(r'(?ms)^\s*- ([^；\n]+)；(.*?)(?=^\s*- |\Z)', section)}


def record_reviews(out, human, text):
    review_section = excerpt(text, '二、E3/E4 独立审查结论', '三、并行审查结论')
    parallel = text.split('三、并行审查结论', 1)[1]
    for disclosure in ('参与定位：否', '参与规则/排序修改：否', '分类前看预测排名：否', REVIEWER,
                       'UTC ' + REVIEW_DATE):
        if any(disclosure not in section for section in (review_section, parallel)):
            raise ValueError(f'Missing explicit disclosure {disclosure}')
    common = {
        'reviewer': REVIEWER, 'source': 'explicit_human_response', 'independence': FLAGS,
        'reviewed_at_utc': REVIEW_DATE, 'human_response': human,
    }
    context_text = findings(excerpt(review_section, 'issue-50939-numeric-date-cast', 'community-68714-v1'))
    context_text.update(findings(excerpt(review_section, 'community-68714-v1', '#64803 后续 helper')))
    helper_text = findings(excerpt(review_section, '#64803 后续 helper／比较证据', 'helper/比较证据判定'))
    source_inventory = load(EXECUTION / 'packet/source-inventory.json')
    sources = {}
    for row in source_inventory['files']:
        path = EXECUTION / 'packet' / row['packet_path']
        raw = path.read_bytes()
        if (sha(path) != row['sha256'] or len(raw) != row['bytes']
                or hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != row['blob_id']):
            raise ValueError(f'Review source drift at {path}')
        sources[row['path']] = {'source': ref(path), 'blob_id': row['blob_id']}
    mechanisms = excerpt(review_section, '- 已读证据支持：', '- 仍缺：')
    gaps = review_section.split('- 仍缺：', 1)[1]
    support = {'conclusion': 'supports', 'reason': ' '.join(mechanisms.split())}
    insufficient = {'conclusion': 'insufficient', 'reason': ' '.join(gaps.split())}
    registry = load(EXECUTION / 'requests.json')
    context_pairs = []
    receipts = []
    for row in registry['requests']:
        request_path = ROOT / row['path']
        request_ref = ref(request_path)
        if request_ref['sha256'] != row['sha256']:
            raise ValueError('Frozen review request drift')
        req = load(request_path)
        if row['kind'] == 'context':
            items = []
            for item in req['items']:
                fields = context_text[Path(item['path']).name]
                classification, reason = fields.split('；理由：', 1)
                if sources[item['path']]['blob_id'] != item['blob_id']:
                    raise ValueError('Review source differs from context request')
                items.append({**item, 'classification': {'无关': 'unrelated', '相关只读上下文': 'relevant'}[classification],
                              'reason': reason})
            result = {
                **common, 'format': 'investigation-context-review-return/v1',
                'request_sha256': request_ref['sha256'],
                **{k: req[k] for k in ('case_id', 'baseline_commit', 'prediction_commit')},
                'input_sha256': req['input']['sha256'],
                'prediction_sha256': req['frozen_prediction']['sha256'], 'items': items,
            }
            name = req['case_id']
        else:
            src = req['source']
            if sources[src['path']]['blob_id'] != src['blob_id']:
                raise ValueError('Followup review source differs from fragment request')
            fields = helper_text[Path(src['path']).name]
            classification, reason = fields.split('；理由：', 1)
            if classification != '相关只读上下文':
                raise ValueError('Unrecognized followup classification')
            result = {
                **common, 'format': 'followup-evidence-review-return/v1',
                'request_sha256': request_ref['sha256'],
                **{k: req[k] for k in ('candidate_commit', 'case_id', 'baseline_commit', 'fragment')},
                'source_evidence': src, 'judgments': {'context': {'conclusion': 'relevant', 'reason': reason},
                'written_evidence': support, 'defect_coverage': insufficient},
            }
            name = Path(src['path']).stem
        path = out / (name + '.return.json')
        save(path, result)
        result_ref = ref(path)
        receipt = consume(ROOT, request_ref, result_ref)
        receipt_path = out / (name + '.receipt.json')
        save(receipt_path, receipt)
        receipts.append(ref(receipt_path))
        if row['kind'] == 'context':
            context_pairs.append((request_ref, result_ref))
    noise = noise_update(ROOT, context_pairs)
    save(out / 'E3-noise-update.json', noise)
    helper_findings = []
    for path, identity in sources.items():
        if Path(path).name not in helper_text:
            continue
        fields = helper_text[Path(path).name]
        classification, reason = fields.split('；理由：', 1)
        if classification != '相关只读上下文':
            raise ValueError('Unrecognized helper classification')
        helper_findings.append({'path': path, **identity, 'classification': 'relevant', 'reason': reason})
    if len(helper_findings) != 4:
        raise ValueError('All four named followup source files must be bound')
    save(out / 'E4-followup.json', {
        **common, 'format': 'independent-followup-summary/v1', 'judgments': helper_findings,
        'written_execution_and_comparison_mechanism': support, 'defect_coverage': insufficient,
        'runtime_Doris_executed': False, 'first_pass_backfilled': False, 'required_test_authority': False,
        'qualification_scope': 'written evidence and identified mechanism only; the returned trial was read-only',
    })
    return noise, receipts, parallel, common


def record_trials(out):
    packet_path = EXECUTION / 'packet/E5-trial/packet.json'
    packet = load(packet_path)
    packet_ref = ref(packet_path)
    totals = dict.fromkeys(('initial_git_bytes', 'initial_index_metadata_bytes', 'fragment_git_bytes',
                           'fragment_cache_bytes', 'fragment_unreported_read_bytes',
                           'returned_excerpt_bytes', 'human_minutes'), 0)
    cases = []
    for task in packet['tasks']:
        case_id = task['case_id']
        source = EXECUTION / 'sessions' / case_id
        intake = consume_trial(ROOT, packet_ref, source.relative_to(ROOT))
        if intake['operator'] != REVIEWER:
            raise ValueError('Operator differs from the returned handoff')
        returned = load(source / 'export.json')
        dest = out / 'E5' / case_id / 'export-artifacts'
        names = {'export.json', 'operator.json', 'reflection.json', 'initial-binding.json', 'session.json'}
        for command in returned['commands']:
            names.update(('commands/{:04d}.json'.format(command['sequence']),
                          command['stdout']['path'], command['stderr']['path']))
        names.update(str(f.relative_to(source)) for f in (source / 'commands').glob('request-*.json'))
        names.add(f'workspace/inputs/{case_id}/source-report.json')
        names.add(f"workspace/inputs/{case_id}/{Path(task['input']).name}")
        run = source / 'workspace/runs' / case_id
        names.add(str((run / 'repair-cycle-input.json').relative_to(source)))
        for f in sorted(run.glob('investigation*/*')):
            if f.is_file() and f.suffix in ('.json', '.jsonl'):
                names.add(str(f.relative_to(source)))
        for name in sorted(names):
            if not (source / name).resolve().is_relative_to(source.resolve()):
                raise ValueError('Returned artifact path escape')
            copy_regular(source / name, dest / name)
        copied = consume_trial(ROOT, packet_ref, dest.relative_to(ROOT))
        if copied != intake:
            raise ValueError('Copied return differs from verified export')
        failures = [c for c in returned['commands'] if c['returncode']]
        read_failures = sum(c['operation'] == 'read' for c in failures)
        reads = returned['final_status']['fragment_resume']['completed_rounds']
        attempts = intake['costs']['fragment_attempts_including_failed']
        if reads + read_failures != attempts:
            raise ValueError('Completed and failed read accounting mismatch')
        receipt = dest.parent / 'receipt.json'
        save(receipt, {**intake, 'export': ref(dest / 'export.json'), 'completed_reads': reads,
                       'failed_read_attempts': read_failures,
                       'failed_commands': [{'sequence': c['sequence'], 'operation': c['operation'],
                                            'returncode': c['returncode'], 'stderr': ref(dest / c['stderr']['path'])}
                                           for c in failures]})
        for key in totals:
            totals[key] += intake['costs'][key]
        cases.append({
            'case_id': case_id, 'receipt': ref(receipt), 'conclusion': intake['reflection']['conclusion'],
            'usefulness': intake['reflection']['usefulness'], 'read_attempts': attempts,
            'completed_reads': reads, 'failed_read_attempts': read_failures,
        })
    result = {'format': 'independent-use-cohort-return/v1', 'status': 'all_three_real_use_exports_validated',
              'packet': packet_ref, 'wheel_sha256': packet['wheel_sha256'], 'candidate_commit': packet['candidate_commit'],
              'operator': REVIEWER, 'cases': cases, 'totals': totals, 'formal_quality_approved': False,
              'release_ready': False}
    save(out / 'E5-summary.json', result)
    return result


def record_parallel(out, section, common):
    rulings = findings(excerpt(section, 'E1 六例裁定', 'E6 有用规则外线索'))
    cases = []
    for name, fields in rulings.items():
        classification, reason = fields.split('；理由：', 1)
        if classification != '证据不足':
            raise ValueError('Unexpected independent ruling value')
        case_id = re.match(r'#(\d+)', name)[1]
        cases.append({'case': case_id, 'decision': 'insufficient', 'reason': reason})
    if {c['case'] for c in cases} != {'60213', '69062', '68715', '64828', '68716', '68722'}:
        raise ValueError('Unexpected independent ruling case IDs')
    e6 = ' '.join(excerpt(section, 'E6 有用规则外线索', 'E7 严格 BE 差异').split())
    e7 = ' '.join(excerpt(section, 'E7 严格 BE 差异', 'E8 历史缺项').split())
    e8 = findings(excerpt(section, 'E8 历史缺项', '补充说明：'))
    requests = EXECUTION / 'packet/parallel-review/materials.json'
    materials = []
    for entry in load(requests):
        original = ROOT / entry['original']
        if sha(original) != entry['sha256']:
            raise ValueError('Original parallel review material changed')
        copy = requests.parent / entry['copy']
        if sha(copy) != entry['sha256']:
            raise ValueError('Packet parallel review material changed')
        materials.append(ref(copy))
    save(out / 'parallel-review.json', {
        **common, 'format': 'independent-parallel-review-return/v1', 'materials': materials,
        'E1': {'cases': cases, 'supported_count': 0},
        'E2': {'new_approved_domain_cases': 0, 'coverage_gate': 'still_blocked'},
        'E6': {'decision': 'insufficient', 'reviewer_reported_useful_families': 1,
               'required_families': 3, 'rule_uncovered_usefulness_gate': 'failed', 'reason': e6},
        'E7': {'decision': 'partial_acceptance_of_counter_cause', 'strict_BE_difference_approved': False, 'reason': e7},
        'E8': {'decision': 'historical_gaps_remain', 'items': e8},
        'release_ready': False,
    })


def recheck_f2(out, noise):
    score = load(F2 / 'result.json')
    before = noise['first_pass']
    request_path = F2 / 'review-51062/request.json'
    request = load(request_path)
    case = next(c for c in score['comparisons'] if c['case_id'] == request['case_id'])
    if (case['added'] != [{'path': request['path'], 'blob_id': request['blob_id'], 'kind': 'test'}]
            or score['original_measurement_preserved'] != [before['complete_hits'], before['scorable']]):
        raise ValueError('F2 supplemental context differs from the pending independent request')
    for row in noise['applied']:
        cid = row['case_id']
        ordinary = ROOT / 'evaluation/f345-navigation-20261117/checks/indexes-replay/replay/reports' / (cid + '.report.json')
        replay = F2 / 'replay/reports' / ordinary.name
        if load(ordinary)['files'] != load(replay)['files']:
            raise ValueError('Returned context must apply to both frozen arms')
    applied = [row['classification'] for row in noise['applied']]
    if len(applied) != 4 or applied.count('unrelated') != 1 or applied.count('relevant') != 3:
        raise ValueError('This receipt must apply all four classifications exactly once')
    extended = score['noise']
    known = extended['known_unrelated'] + applied.count('unrelated')
    unknown = extended['unclassified'] - len(applied)
    baseline = Fraction(before['known_unrelated'], before['context_count'])
    worst = Fraction(known + unknown, extended['contexts'])
    delta = worst - baseline
    if before['unclassified_context_count'] != 0 or unknown != 1 or delta <= 0:
        raise ValueError('Unexpected current F2 comparison state')
    save(out / 'F2-noise-recheck.json', {
        'format': 'f2-after-independent-baseline-classification/v1',
        'frozen_experiment': ref(F2 / 'result.json'), 'ordinary_update': ref(out / 'E3-noise-update.json'),
        'ordinary_first_pass_hits': [8, 9], 'experimental_retrieval_hits': [9, 9],
        'ordinary_noise_exact': [before['known_unrelated'], before['context_count']],
        'experimental_noise': {'known_unrelated': known, 'contexts': extended['contexts'],
                               'unclassified': unknown, 'upper': [known + unknown, extended['contexts']]},
        'worst_paired_delta': [delta.numerator, delta.denominator],
        'fixed_upper_cap_passes': worst <= Fraction(36, 84), 'paired_nonincrease_passes': False,
        'unclassified_test': ref(request_path),
        'if_test_relevant': {'noise': [known, extended['contexts']],
                            'paired_delta': list((Fraction(known, extended['contexts']) - baseline).as_integer_ratio())},
        'new_prediction_runs': 0, 'activate_experimental_mode': False, 'release_ready': False,
    })


def main():
    out = HERE / 'intake'
    out.mkdir()
    human_path = HERE / 'human-response.txt'
    human = ref(human_path)
    noise, receipts, parallel, common = record_reviews(out, human, human_path.read_text())
    trial = record_trials(out)
    record_parallel(out, parallel, common)
    recheck_f2(out, noise)
    save(out / 'completed.json', {
        'format': 'independent-validation-consumption/v1', 'human_response': human, 'review_receipts': receipts,
        'classified_initial_contexts': len(noise['applied']), 'actual_completed_use_tasks': len(trial['cases']),
        'positive_full_usefulness_conclusions': sum(c['usefulness'] == 'useful' for c in trial['cases']),
        'formal_quality_proof': 'blocked_by_independent_results_and_remaining_coverage',
        'formal_release_ready': False, 'new_predictions_or_runtime_runs': 0,
    })


if __name__ == '__main__':
    main()
