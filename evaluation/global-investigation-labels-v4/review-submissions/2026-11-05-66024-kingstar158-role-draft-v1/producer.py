"""Normalize one actual source review into an unapproved evaluator draft."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil

from evaluation.review_consumption import payload_digest
from evaluation.review_role_normalization import normalize_context_payload


ROOT=Path(__file__).resolve().parents[2]
PACKET=ROOT/'evaluation/global-investigation-labels-v4/review-requests/2026-11-05-clean-570fb18-context-v1'
CASE='community-66024-v1'
ROLES={'必要职责文件':'required_files','必要 companion':'required_companions',
       '只读相关':'read_only_context','无关':'unrelated_paths'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_packet(packet):
    """Only the human form may change; original inventory stays immutable."""
    manifest=json.loads((packet/'inventory.json').read_bytes())
    expected={r['path'] for r in manifest['files']}
    backup='review-form.pre-fill.bak.md'
    actual={str(p.relative_to(packet)) for p in packet.rglob('*') if p.is_file()}
    if actual != expected|{'inventory.json',backup}:
        raise ValueError('unexpected review packet member')
    if any(p.is_symlink() for p in packet.rglob('*')):
        raise ValueError('symlink review packet member')
    for row in manifest['files']:
        path=PurePosixPath(row['path'])
        if path.is_absolute() or '..' in path.parts or str(path)!=row['path']:
            raise ValueError('unsafe inventory member')
        original=packet/(backup if row['path']=='review-form.md' else row['path'])
        if original.stat().st_size!=row['size_bytes'] or sha(original)!=row['sha256']:
            raise ValueError('original review packet bytes drifted')
    document=json.loads((packet/'source-review.json').read_bytes())
    if len(document['cases'])!=1 or document['cases'][0]['case_id']!=CASE:
        raise ValueError('single frozen case required')
    case=document['cases'][0]
    if case['baseline_outcome']!='unavailable' or case['human_approval'] is not None:
        raise ValueError('frozen unapproved unavailable case required')
    if sha(packet/'inputs'/f'{CASE}.yaml')!=case['input_sha256']:
        raise ValueError('input binding drift')
    for row in case['context']:
        source=packet/row['source'];raw=source.read_bytes()
        if sha(source)!=row['source_sha256'] or hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=row['blob_id']:
            raise ValueError('source blob drift')
    return case


def payload_from_form(case, text):
    groups={name:[] for name in ROLES.values()};reasons={};labels={}
    for line in text.splitlines():
        match=re.fullmatch(r'\| `([^`]+)` \| ([^|]+) \| (.+) \|',line)
        if not match:continue
        path,role,reason=match.groups()
        if path in labels or role not in ROLES:
            raise ValueError('duplicate or unresolved source role')
        labels[path]=role;reasons[path]=reason;groups[ROLES[role]].append(path)
    sources={r['path']:r['blob_id'] for r in case['context']}
    if set(labels)!=set(sources) or not groups['required_files']:
        raise ValueError('all frozen context paths need explicit roles')
    payload={'case_id':CASE,'baseline_commit':case['baseline_commit'],'input_sha256':case['input_sha256'],
        'responsibility_groups':[{k:sorted(groups[k]) for k in
            ('required_files','required_companions','read_only_context')}],
        'relevant_context_paths':[],'unrelated_paths':sorted(groups['unrelated_paths']),
        'source_blobs':dict(sorted(sources.items()))}
    normalized,_=normalize_context_payload(payload)
    if normalized!=payload:raise ValueError('unexpected role normalization')
    return payload,labels,reasons


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def prepare(output):
    case=checked_packet(PACKET)
    source=PACKET/'review-form.md';text=source.read_text()
    payload,roles,reasons=payload_from_form(case,text)
    clarification=('原表“不据此追加结构化标签”的本意是：填表时尚无精确 payload，'
        '因此不能自动计入正式批准数量；不反对生成待本人核对哈希的草案。'
        '该解释来自本轮用户明确澄清，与支持源码职责的结论不矛盾。'
        '本轮仅授权规范化草案，不是精确 payload 的本人最终批准。')
    package={'format':'pending-source-responsibility-payloads/v1','status':'draft','recorded_on':'2026-11-05',
        'reviewer':'kingstar158','scope':[CASE],
        'source_submission_sha256':sha(source),'source_pre_fill_sha256':sha(PACKET/'review-form.pre-fill.bak.md'),
        'source_review_sha256':sha(PACKET/'source-review.json'),'source_inventory_sha256':sha(PACKET/'inventory.json'),
        'source_packet':str(PACKET.relative_to(ROOT)),
        'approval_interpretation':clarification,
        'limitations':{'old_contract_status':'unavailable','runtime_validation':'not_performed',
            'counts_as_complete_paired_localization_success':False,'counts_toward_twelve_case_gate':False,
            'counts_toward_six_domain_gate':False,'other_cases_approved':False},
        'rows':[{'case_id':CASE,'status':'pending_personal_exact_payload_confirmation',
            'source_decision':'支持源码职责；未运行验证，不计完整两臂定位成功',
            'payload':payload,'payload_sha256':payload_digest(payload),'human_approval':None,
            'source_roles':roles,'source_rationales':reasons}],
        'human_approved':False,'new_structured_labels_approved':0,'quality_metrics_calculated':False,
        'allowed_files':[],'required_tests':[],'automatic_mutation_authorized':False,'approval_authorizes_release':False}
    output.mkdir(parents=True,exist_ok=False)
    write(output/'draft.json',package)
    shutil.copyfile(source,output/'source-submission.md')
    shutil.copyfile(PACKET/'review-form.pre-fill.bak.md',output/'source-pre-fill.md')
    shutil.copyfile(PACKET/'inputs'/f'{CASE}.yaml',output/'input.yaml')
    shutil.copyfile(Path(__file__),output/'producer.py')
    hashes={'bundle_file':'draft.json','bundle_file_sha256':sha(output/'draft.json'),
        'bundle_canonical_sha256':payload_digest(package),'payload_json_pointer':'/rows/0/payload',
        'payload_sha256':payload_digest(payload),
        'canonical_serialization':'json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")',
        'canonical_trailing_newline':False,
        'bundle_raw_bytes':'draft.json entire raw UTF-8 file, including its final LF; no fields excluded',
        'payload_scope':'rows[0].payload only; status/approval/rationale/limitations remain outside payload and are bound by bundle hashes',
        'self_hash_policy':'draft.json has no bundle self-hash; hashes.json is a separate sidecar, not part of draft.json'}
    write(output/'hashes.json',hashes)
    (output/'README.md').write_text('# community-66024-v1：待本人确认的单例职责草案\n\n'
        +clarification+'\n\n'
        'draft.json 只含一例，status=draft，human_approval=null，正式批准仍为零。\n'
        '旧契约 unavailable、未运行验证、不计完整两臂定位成功及覆盖门槛限制均保留。\n'
        'QueryStatsAction 与 databases-auth suite 保持 required_companions，不并入 read_only_context；\n'
        'Tag.java 保持 unrelated_paths，原理由和全部 14 项分类逐字转录在 source_rationales/source_roles。\n'
        'source-submission.md 与 source-pre-fill.md 按原字节归档；未修改旧表、旧清单、旧草案或旧汇总。\n\n'
        '## 哈希边界\n\n'
        'hashes.json 给出 draft.json 原始文件 SHA-256、规范化整包 SHA-256及单例 payload SHA-256。\n'
        '规范化沿用 sort_keys=True、separators=(",",":")、默认 ensure_ascii=True、UTF-8、无尾换行；\n'
        '未更换既有 payload_digest 口径。展示用 draft.json 是缩进/非 ASCII 转义 JSON，原始文件哈希因此另列。\n'
        '“整包”在此明确指 draft.json 全文，不是整个目录或 ZIP；限制和确认解释均由整包哈希绑定。\n'
        'inventory.json 则绑定本目录其余所有文件的原始字节，且不自包含。\n\n'
        '## 独立重算（在本目录运行）\n\n```python\n'
        'import hashlib, json\nfrom pathlib import Path\n'
        'raw = Path("draft.json").read_bytes()\ndoc = json.loads(raw)\n'
        'def canonical_sha(value):\n'
        '    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")\n'
        '    return hashlib.sha256(data).hexdigest()\n'
        'print("bundle_file_sha256", hashlib.sha256(raw).hexdigest())\n'
        'print("bundle_canonical_sha256", canonical_sha(doc))\n'
        'print("payload_sha256", canonical_sha(doc["rows"][0]["payload"]))\n```\n',encoding='utf-8')
    write(output/'inventory.json',{'files':[{'path':p.name,'size_bytes':p.stat().st_size,'sha256':sha(p)}
        for p in sorted(output.iterdir()) if p.is_file()]})
    return {**hashes,'material_inventory_sha256':sha(output/'inventory.json')}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(prepare(args.output),ensure_ascii=False,indent=2))
