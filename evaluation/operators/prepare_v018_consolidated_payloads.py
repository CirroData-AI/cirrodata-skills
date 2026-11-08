"""Normalize filled review prose into unsigned payloads; never manufacture approval."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.review_consumption import paths, payload_digest


PACK_SHA = '87e07822b89da402034df1830cbabc0277de926b5f760eb47d85000f42fc1d7a'
DOMAINS = ('FE analysis/rewrite', 'BE scalar/execution', 'LOAD/protocol',
           'storage/recovery', 'catalog/schema-change', 'auth/transaction')
FIELDS = ('本人姓名', '是否参与此例定位', '是否参与规则修改', '形成结论前是否看过预测排名',
          '结论（支持精确payload／驳回／证据不足／基线不适用）', '新增上下文逐路径分类及源码依据',
          '必要职责／companion 修订（没有则写无）', '领域／问题族／规则覆盖／跨层／自主或辅助及依据',
          '本人确认的规范化 payload SHA256', '限制及仍缺证据')
CLASS = {'无关': 'unrelated', '只读上下文': 'read_only_context',
         '相关上下文': 'relevant_context', '需修订职责组': 'responsibility_revision_required'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def parse(text):
    sections = re.split(r'^## ([\w.-]+)\s*\n', text, flags=re.M)
    rows = {}
    for cid, section in zip(sections[1::2], sections[2::2]):
        if cid in rows:
            raise ValueError('duplicate response case')
        found = list(re.finditer(r'^- ([^\n：]+)：', section, re.M))
        fields = {}
        for i, match in enumerate(found):
            name = match[1]
            if name not in FIELDS or name in fields:
                raise ValueError('unknown/duplicate response field: ' + name)
            fields[name] = section[match.end():found[i + 1].start() if i + 1 < len(found) else len(section)].strip()
        if set(fields) != set(FIELDS):
            raise ValueError('missing response field: ' + cid)
        classifications = []
        for match in re.finditer(r'^\s*- `([^`]+)`：([^。\n]+)。([^\n]*)',
                                 fields[FIELDS[5]], re.M):
            paths([match[1]])
            classifications.append({'path': match[1], 'classification': CLASS.get(match[2].strip()),
                                    'literal_classification': match[2].strip(), 'basis': match[3].strip()})
        if len({r['path'] for r in classifications}) != len(classifications):
            raise ValueError('duplicate classified path: ' + cid)
        groups, current = [], None
        for line in fields[FIELDS[6]].splitlines():
            start = re.match(r'\s*- 组\d+ required：(.*)', line)
            if start:
                current = {'required_files': re.findall(r'`([^`]+)`', start[1]),
                           'required_companions': [], 'read_only_context': []}
                groups.append(current)
            elif current is not None:
                for label, field in (('companion', 'required_companions'), ('只读', 'read_only_context')):
                    match = re.match(r'\s*' + label + r'：(.*)', line)
                    if match:
                        current[field] = re.findall(r'`([^`]+)`', match[1])
        decision = fields[FIELDS[4]]
        kind = ('evidence_insufficient' if '证据不足' in decision else 'baseline_not_applicable'
                if '基线不适用' in decision else 'supports_proposal' if '支持' in decision
                else 'rejects_proposal' if '驳回' in decision else 'unknown')
        rows[cid] = {'literal_fields': fields, 'classifications': classifications,
                     'proposed_groups': groups, 'decision_kind': kind,
                     'draft_marked_fields': [k for k, v in fields.items()
                         if any(marker in v for marker in ('Agent草稿', '非本人确认', '本草稿不是批准',
                                                         '不是人工批准', '不是任何人的批准'))]}
    return rows


def normalize(existing, groups, classifications):
    """Explicit required/companion roles supersede ordinary relevant context only."""
    groups = copy.deepcopy(existing['responsibility_groups'] if existing else groups)
    if not groups:
        return None, ['responsibility_groups_unresolved'], []
    relevant = set(existing['relevant_context_paths']) if existing else set()
    unrelated = set(existing['unrelated_paths']) if existing else set()
    notes, gaps = [], []
    necessary, read_only = set(), set()
    for group in groups:
        for field in group:
            group[field] = sorted(paths(group[field]))
        if not group['required_files'] or set(group['required_files']) & set(group['required_companions']):
            gaps.append('invalid_or_overlapping_necessary_roles')
        own = set(group['required_files'] + group['required_companions'])
        if own & set(group['read_only_context']):
            gaps.append('necessary_and_read_only_role_conflict')
        necessary |= own
        read_only |= set(group['read_only_context'])
    for row in classifications:
        path, kind = row['path'], row['classification']
        if kind == 'unrelated':
            if path in necessary | read_only | relevant:
                gaps.append('unrelated_role_conflict:' + path)
            unrelated.add(path)
        elif kind in ('read_only_context', 'relevant_context'):
            if path in unrelated:
                gaps.append('relevant_unrelated_conflict:' + path)
            if path in necessary:
                notes.append({'path': path, 'normalization': 'explicit_necessary_role_retained_not_duplicated_as_context'})
            elif kind == 'read_only_context':
                if path not in read_only:
                    groups[0]['read_only_context'].append(path)
                    read_only.add(path)
            elif path not in read_only:
                relevant.add(path)
        elif kind == 'responsibility_revision_required':
            if path not in necessary:
                gaps.append('responsibility_revision_not_resolved_by_explicit_groups:' + path)
        else:
            gaps.append('unrecognized_classification:' + path)
    relevant -= necessary | read_only
    for group in groups:
        group['read_only_context'] = sorted(set(group['read_only_context']))
    return {'responsibility_groups': groups, 'relevant_context_paths': sorted(relevant),
            'unrelated_paths': sorted(unrelated)}, gaps, notes


def review_contract_facts(appendix, packet, response_hash):
    """Consume an explicit correction appendix, never the known bad sealed flag."""
    verify_inventory(appendix.parent)
    data = json.loads(appendix.read_bytes())
    if (data.get('status') != 'factual_provenance_appendix_not_approval'
            or data.get('sealed_packet_inventory_sha256') != sha(packet / 'inventory.json')
            or data.get('response_sha256') != response_hash
            or data.get('human_approval') is not None or data.get('new_approved_labels') != 0):
        raise ValueError('exact unsigned provenance appendix/response binding required')
    # This source-only operator accepts the repository's fixed handoff layout.
    root = packet.parents[3]
    facts = {}
    for cid, sides in data['prediction_input_audit'].items():
        baseline = sides['baseline']
        for reference in baseline['materials'].values():
            if reference is None:
                continue
            path = root / reference['path']
            if not path.resolve().is_relative_to(root.resolve()) or sha(path) != reference['sha256']:
                raise ValueError('provenance material path/hash drift')
        if 'manifest' in baseline:
            reference = baseline['manifest']
            path = root / reference['path']
            if not path.resolve().is_relative_to(root.resolve()) or sha(path) != reference['sha256']:
                raise ValueError('baseline manifest drift')
            arm = json.loads(path.read_bytes())['cases'][cid]
            if (arm.get('contract') is None) != (baseline['materials']['contract'] is None):
                raise ValueError('contract availability differs from original arm')
        facts[cid] = baseline['materials']['contract'] is None
    return facts


def prepare(packet, response, output, confirmation, repositories, provenance_appendix):
    if sha(packet / 'inventory.json') != PACK_SHA:
        raise ValueError('exact consolidated packet required')
    verify_inventory(packet)
    drafts = json.loads((packet / 'review-drafts.json').read_bytes())
    expected = {r['case_id']: r for r in drafts['cases']}
    response_raw = response.read_bytes()
    response_hash = hashlib.sha256(response_raw).hexdigest()
    responses = parse(response_raw.decode('utf-8'))
    if set(responses) != set(expected):
        raise ValueError('response must retain all twenty cases')
    contract_facts = review_contract_facts(provenance_appendix, packet, response_hash)
    if set(contract_facts) != set(expected):
        raise ValueError('provenance appendix must retain all twenty cases')
    output.mkdir(parents=True, exist_ok=False)
    (output / 'payloads').mkdir()
    (output / 'sources').mkdir()
    with (output / 'response.original.md').open('xb') as handle:
        handle.write(response_raw)
    shutil.copyfile(Path(__file__), output / 'operator.py')
    rows, refs = [], []
    for cid, raw in responses.items():
        draft = expected[cid]
        fields = raw['literal_fields']
        gaps = []
        wanted = {r['path'] for r in draft['new_context_classifications']}
        allowed = set(draft['two_arm_context_paths_sorted_not_ranked'])
        given = {r['path'] for r in raw['classifications']}
        if wanted - given or given - allowed:
            gaps += ['classification_missing:' + p for p in sorted(wanted - given)]
            gaps += ['classification_extra:' + p for p in sorted(given - allowed)]
        prior = draft['existing_exact_label_preserved']
        groups = raw['proposed_groups']
        if prior and groups and groups != prior['responsibility_groups']:
            gaps.append('explicit_responsibility_revision_requires_separate_confirmation')
        normalized, role_gaps, notes = normalize(prior, groups, raw['classifications'])
        gaps += role_gaps
        payload = None
        proposal_hash = None
        # Insufficient/non-applicable cases keep their prose and conditional
        # alternatives, but never become a positive source-label payload.
        if raw['decision_kind'] == 'supports_proposal' and normalized is not None:
            payload = {k: draft[k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
            payload.update(normalized, source_blobs={})
            repo = repositories[draft['baseline_commit']]
            if (subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip()
                    != draft['baseline_commit'] or subprocess.check_output(
                        ['git', '-C', str(repo), 'status', '--porcelain', '--untracked-files=all'])):
                raise ValueError('exact clean source required')
            # A path written in a group may retain the previous Java module
            # prefix while the response's own classification names its exact
            # current module. Only a unique same-package path already present
            # in the response can normalize this typo; record it for approval.
            for group in normalized['responsibility_groups']:
                for field in group:
                    for i, path in enumerate(group[field]):
                        if '/src/main/java/' not in path:
                            continue
                        suffix = path.split('/src/main/java/', 1)[1]
                        matches = [r['path'] for r in raw['classifications']
                                   if r['path'] != path and r['path'].endswith('/src/main/java/' + suffix)]
                        old = subprocess.run(['git', '-C', str(repo), 'cat-file', '-e',
                            draft['baseline_commit'] + ':' + path], capture_output=True)
                        if old.returncode and len(matches) == 1:
                            new = subprocess.run(['git', '-C', str(repo), 'cat-file', '-e',
                                draft['baseline_commit'] + ':' + matches[0]], capture_output=True)
                            if not new.returncode:
                                group[field][i] = matches[0]
                                notes.append({'normalization': 'missing_module_prefix_to_unique_same_java_package_in_response',
                                              'original_path': path, 'path': matches[0], 'requires_personal_confirmation': True})
                    group[field] = sorted(set(group[field]))
            all_paths = set(normalized['relevant_context_paths'] + normalized['unrelated_paths'])
            for group in normalized['responsibility_groups']:
                all_paths |= set(sum(group.values(), []))
            if len(all_paths) > 128:
                gaps.append('source_path_budget_exceeded')
            for path in sorted(all_paths):
                paths([path])
                result = subprocess.run(['git', '-C', str(repo), 'rev-parse',
                    draft['baseline_commit'] + ':' + path], capture_output=True, text=True)
                if result.returncode:
                    gaps.append('source_path_missing:' + path)
                    continue
                blob = result.stdout.strip()
                if prior and path in prior['source_blobs'] and prior['source_blobs'][path] != blob:
                    raise ValueError('existing exact source binding drift')
                content = subprocess.check_output(['git', '-C', str(repo), 'cat-file', 'blob', blob])
                target = output / 'sources' / (blob + '.blob')
                if not target.exists():
                    with target.open('xb') as handle:
                        handle.write(content)
                payload['source_blobs'][path] = blob
                refs.append({'case_id': cid, 'path': path, 'blob_id': blob,
                             'source': str(target.relative_to(output)), 'sha256': sha(target)})
            proposal_hash = payload_digest(payload)
            write(output / 'payloads' / (cid + '.source.json'), payload)
        coverage = fields[FIELDS[7]]
        if any(token in coverage for token in ('analyst_added_after_prediction', '冻结预测后人工补查', '人工补查路径')):
            gaps.append('assistance_semantics_not_determined_by_post_prediction_label_review')
        if raw['draft_marked_fields']:
            gaps.append('agent_draft_fields_not_personally_confirmed')
        if groups and any(word in fields[FIELDS[6]] for word in ('条件化', '备选：若', '暂定')):
            gaps.append('conditional_modification_alternatives_remain_unresolved')
        if normalized and any(p.endswith(('.groovy', '.sql', '.out')) or '/test/' in p or '/tests/' in p
                              for g in normalized['responsibility_groups']
                              for p in g['required_files'] + g['required_companions']):
            gaps.append('necessary_test_evidence_not_in_source_only_top5_scoring_protocol')
        if contract_facts[cid]:
            gaps.append('old_contract_unavailable_retained')
        gaps.append('exact_new_payload_personal_confirmation_pending')
        rows.append({'case_id': cid, 'status': 'pending_not_approved', **raw,
            'proposed_source_payload': 'payloads/' + cid + '.source.json' if payload is not None else None,
            'proposed_source_payload_sha256': proposal_hash,
            'previous_approval_preserved': prior['human_approval'] if prior else None,
            'coverage_prose_preserved_without_inferred_approval': coverage,
            'normalization_notes': notes, 'gaps': gaps, 'human_approval': None,
            'formal_labels_added': 0, 'runtime_verified': False})
    if sha(response) != response_hash:
        raise ValueError('response changed during normalization; retain attempt, do not approve')
    write(output / 'pending-payloads.json', {'status': 'pending', 'response_sha256': response_hash,
        'source_packet_inventory_sha256': PACK_SHA, 'cases': rows, 'human_approval': None,
        'provenance_appendix_sha256': sha(provenance_appendix),
        'canonical_payload_serialization': 'json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")',
        'new_approved_labels': 0, 'quality_metrics_calculated': False, 'release_ready': False})
    write(output / 'source-references.json', {'files': refs, 'complete_git_blobs': True})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    lines = ['# 规范化 payload 本人确认（包外，待填写）', '',
        '先核对原回执中的 Agent 草稿标记及以下疑点，不能只签哈希。',
        '填写本人已复核并支持的精确 payload；不支持或证据不足可逐例保留。',
        'assistance 指被评估预测产生前是否得到人工文件/符号提示，不是审查者为建立标签而补读源码。',
        '规范化源码标签不批准尚有 Agent 草稿标记的领域/覆盖，也不证明 Doris 运行定位成功。',
        '哈希算法只对逐例 .source.json 内容规范化计算，不对本 Markdown 或整个包计算。', '']
    for row in rows:
        lines += ['## ' + row['case_id'], '', '- 原结论：' + row['literal_fields'][FIELDS[4]],
            '- 待确认源码 payload：`' + (row['proposed_source_payload'] or '无正面 payload；保留证据不足/不适用') + '`',
            '- SHA256：`' + (row['proposed_source_payload_sha256'] or '不适用') + '`',
            '- 尚待核对：' + '；'.join(row['gaps']), '- 本人姓名：', '- 本人结论／需修订字段：',
            '- 本人独立复算的完整 SHA256：', '']
    with confirmation.open('x') as handle:
        handle.write('\n'.join(lines).rstrip() + '\n')
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'),
            'cases': len(rows), 'source_payloads': sum(r['proposed_source_payload'] is not None for r in rows),
            'new_approvals': 0, 'confirmation': str(confirmation)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('packet', 'response', 'output', 'confirmation'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    parser.add_argument('--provenance-appendix', type=Path, required=True,
                        help='exact current-response bound factual correction, not human approval')
    args = parser.parse_args()
    repos = {k: Path(v) for k, v in (value.split('=', 1) for value in args.repo)}
    print(json.dumps(prepare(args.packet.resolve(), args.response.resolve(), args.output.resolve(),
                             args.confirmation.resolve(), repos, args.provenance_appendix.resolve())))
