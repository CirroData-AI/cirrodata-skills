"""Record the explicit single-payload human approval; never repair/release authority."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil

from evaluation.review_consumption import consume_reviews, payload_digest
from evaluation.investigation_quality import evaluate

ROOT=Path(__file__).resolve().parents[2]
PACKET=ROOT/'evaluation/global-investigation-labels-v4'
DRAFT=PACKET/'review-submissions/2026-11-05-66024-kingstar158-role-draft-v1'
CASE='community-66024-v1'
EXPECTED_RAW='7d10a77bcb3726d592403e64d9a19b6b7e0b6af54d4c39af222b464bc4cd39fc'
EXPECTED_CANONICAL='7d352e53dd08a4d053f16c8fcaab3eaff238ba9eceaf219bbb7a6ccc53b020e4'
EXPECTED_PAYLOAD='a55ecc593fd25541237b681c51bed00270d9fcf53bdb5233a16e0c996bc6de81'
REPO=Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def packet_ref(path):return {'path':str(path.relative_to(PACKET)),'sha256':sha(path)}
def root_ref(path):return {'path':str(path.relative_to(ROOT)),'sha256':sha(path)}


def accept(output):
    output=output.resolve()
    if not output.is_relative_to(PACKET):
        raise ValueError('approval output must remain in evaluator packet')
    draft=read(DRAFT/'draft.json');row=draft['rows'][0]
    assert sha(DRAFT/'draft.json')==EXPECTED_RAW and payload_digest(draft)==EXPECTED_CANONICAL
    assert len(draft['rows'])==1 and row['case_id']==CASE and row['human_approval'] is None
    assert row['payload_sha256']==payload_digest(row['payload'])==EXPECTED_PAYLOAD
    assert sha(DRAFT/'source-submission.md')==draft['source_submission_sha256']
    output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(DRAFT/'source-submission.md',output/'source-submission.md')
    receipt={'record_type':'exact_source_responsibility_payload_approval','reviewer':'kingstar158',
        'source':'explicit_human_response_in_current_conversation','verbatim_reply':'批准',
        'scope':[CASE],'approved_draft_file_sha256':EXPECTED_RAW,
        'approved_draft_canonical_sha256':EXPECTED_CANONICAL,'approved_payload_sha256':EXPECTED_PAYLOAD,
        'source_submission_sha256':draft['source_submission_sha256'],
        'interpretation':'Approval follows the displayed exact one-case payload and bundle hashes; no approval is transferred to other drafts or cases.',
        'limitations':draft['limitations'],'runtime_verified':False,
        'approval_authorizes_editing':False,'approval_authorizes_release':False}
    write(output/'approval-receipt.json',receipt)
    previous_path=PACKET/'review-submissions/2026-11-05-summary-v6.json'
    previous=read(previous_path);previous_sha=sha(previous_path)
    prior_row=next(r for r in previous['records'] if r['case_id']==CASE)
    decision={'record_type':'human_responsibility_review','case_id':CASE,'reviewer':'kingstar158',
        'recorded_on':'2026-11-05','decision':'supports_responsibility_draft',
        'source':'explicit_human_form_and_exact_payload_approval',
        'source_submission':packet_ref(output/'source-submission.md')['path'],
        'source_submission_sha256':sha(output/'source-submission.md'),
        'packet_sha256':previous['packet_sha256'],
        'supersedes_review_record':prior_row['record'],'supersedes_review_sha256':prior_row['sha256'],
        'approved_payload_sha256':EXPECTED_PAYLOAD,'approval_receipt':packet_ref(output/'approval-receipt.json'),
        'previous_review_preserved':True,'runtime_verified':False,'metric_eligible':False,
        'limitations':draft['limitations'],'approval_authorizes_editing':False,'approval_authorizes_release':False}
    write(output/'case-review.json',decision)
    # Project only already-attested historical cases into the effective view.
    # This is not another signature or a new conclusion for the other ten cases.
    for name,key in (('historical-independence-projection','independence_attestation_record'),
                     ('historical-attribution-projection','attribution_correction_record')):
        source=PACKET/previous[key];projection=read(source)
        assert CASE in projection['affected_case_ids']
        projection['affected_case_ids']=[cid for cid in projection['affected_case_ids'] if cid!=CASE]
        projection['derivation']={'source':packet_ref(source),'operation':'retain all prior affected IDs except superseded single case',
            'excluded_case':CASE,'new_human_response':False,'historical_original_unchanged':True}
        projection['effective_projection_scope']='Historical attestation/attribution retained for ten other cases, not reapproved.'
        if name=='historical-independence-projection':
            projection['independent_responsibility_drafts_supported']=8
        write(output/(name+'.json'),projection)
    independence={'record_type':'human_review_independence_attestation','recorded_on':'2026-11-05',
        'source':'explicit_human_form_followed_by_exact_payload_approval','reviewer':'kingstar158',
        'prior_summary':str(previous_path.relative_to(PACKET)),'prior_summary_sha256':previous_sha,
        'packet_sha256':previous['packet_sha256'],'affected_case_ids':[CASE],
        'independence_attested':True,'participated_in_localization':False,'participated_in_rule_changes':False,
        'prediction_rankings_viewed_before_conclusion':False,
        'source_submission_sha256':sha(output/'source-submission.md'),
        'approval_receipt':packet_ref(output/'approval-receipt.json'),
        'confirmation_scope':'Only the declared review process and source roles of community-66024-v1; no new case count.',
        'runtime_verified':False,'approval_authorizes_editing':False,'approval_authorizes_release':False}
    write(output/'personal-independence.json',independence)
    records=copy.deepcopy(previous['records'])
    current=next(r for r in records if r['case_id']==CASE)
    current.update(record=packet_ref(output/'case-review.json')['path'],sha256=sha(output/'case-review.json'),
        reviewer='kingstar158',reviewer_attribution_basis='new_personal_single_case_review_not_rename_of_old_review',
        metric_eligible=False,metric_eligibility_reason='old_contract_unavailable_no_coverage_approval_no_runtime')
    summary={'record_type':'responsibility_review_submission_effective_summary','recorded_on':'2026-11-05',
        'status':'one_exact_source_role_label_approved_quality_still_blocked',
        'source_submission':packet_ref(output/'source-submission.md')['path'],
        'source_submission_sha256':sha(output/'source-submission.md'),'packet_sha256':previous['packet_sha256'],
        'supersedes_summary':str(previous_path.relative_to(PACKET)),'supersedes_summary_sha256':previous_sha,
        'independence_attestations':[packet_ref(output/'historical-independence-projection.json'),
                                     packet_ref(output/'personal-independence.json')],
        'reviewer_corrections':[packet_ref(output/'historical-attribution-projection.json')],
        'records':records,'total_case_responses':17,'new_case_responses':0,
        'independently_reviewed_responses':11,'previous_structured_labels_verified':0,
        'new_exact_payload_approvals':1,'approval_authorizes_editing':False,'approval_authorizes_release':False,
        'metrics_calculated':False,'responsibility_recall':None,'unrelated_context_fraction':None}
    write(output/'summary-v7.json',summary)
    label={**row['payload'],'human_approval':{'reviewer':'kingstar158','independence_attested':True,
        'source':'explicit_human_response','approved_payload_sha256':EXPECTED_PAYLOAD}}
    write(output/'structured-labels.json',{'format':'investigation-structured-labels/v1',
        'summary_sha256':sha(output/'summary-v7.json'),'cases':[label]})
    repositories={label['baseline_commit']:REPO}
    consumed=consume_reviews(PACKET,output/'summary-v7.json',sha(output/'summary-v7.json'),
        structured_path=output/'structured-labels.json',structured_sha256=sha(output/'structured-labels.json'),
        repositories=repositories)
    assert consumed['structured_labels_verified']==1 and consumed['independent_responses']==11
    write(output/'consumption.json',consumed)
    archived=ROOT/'evaluation/evidence/0.18.0/clean-570fb18-v1/quality'
    def rebase(value):
        if isinstance(value,list):return [rebase(v) for v in value]
        if not isinstance(value,dict):return value
        result={}
        for k,v in value.items():
            if k=='path':
                if v.startswith('control/'):v=v.removeprefix('control/')
                elif v.startswith('investigation/evidence/'):
                    v=v.replace('investigation/evidence/','evaluation/evidence/0.18.0/clean-570fb18-v1/investigation/',1)
                else:raise ValueError('unexpected archived arm reference')
                result[k]=v
            else:result[k]=rebase(v)
        return result
    for name in ('baseline','candidate'):write(output/(name+'.json'),rebase(read(archived/(name+'.json'))))
    quality=evaluate(ROOT,PACKET,output/'summary-v7.json',sha(output/'summary-v7.json'),
        root_ref(output/'baseline.json'),root_ref(output/'candidate.json'),
        root_ref(ROOT/'evaluation/global-investigation-v1/thresholds-v1.json'),
        root_ref(ROOT/'evaluation/global-investigation-v1/input-lock.json'),
        structured_path=output/'structured-labels.json',structured_sha=sha(output/'structured-labels.json'),
        repositories=repositories)
    assert quality['status']=='blocked' and quality['structured_labels_verified']==1
    assert quality['scored_autonomous_cases']==quality['scored_assisted_cases']==0
    assert quality['original_metrics'] is None and quality['quality_metrics_calculated'] is False
    case=next(c for c in quality['cases'] if c['case_id']==CASE)
    assert 'original_contract_or_attempt_unavailable' in case['gaps'] and 'approved_coverage_required' in case['gaps']
    assert case['unclassified_context_paths']==[]
    write(output/'quality-blocked.json',quality)
    shutil.copyfile(Path(__file__),output/'producer.py')
    (output/'README.md').write_text('# 单例精确源码职责批准\n\n'
        '用户在精确草案/包哈希展示后明确回复“批准”。仅 community-66024-v1 转为已批准源码职责标签。\n'
        '待审草案原字节和 human_approval=null 保留，新批准写入独立记录；其他六例旧草案不转正。\n'
        '当前有效摘要为本目录 summary-v7.json：本人复核只接替本例的有效视图，不重命名或删除旧复核。\n'
        '另十例旧独立性/署名仅投影保留，引用旧原件和哈希，不是新签署或新结论。\n'
        '实际消费结果：11 个独立案例（不加成 12），1 个结构化标签，0 个可评分案例。\n'
        '旧契约 unavailable、未运行验证、不计完整两臂定位成功、未批准覆盖均保留；质量 blocked/null。\n'
        '新两臂清单只适配归档相对路径，全部原始输入、报告、契约和清单字节不变。\n'
        '标签和批准不进入预测/Candidate，不扩大编辑、Executor 或发布权限。\n',encoding='utf-8')
    write(output/'inventory.json',{'files':[{'path':p.name,'size_bytes':p.stat().st_size,'sha256':sha(p)}
        for p in sorted(output.iterdir()) if p.is_file()]})
    return {'structured_labels_verified':1,'independent_cases':11,'scored_cases':0,
        'quality_status':'blocked','approved_payload_sha256':EXPECTED_PAYLOAD}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(accept(args.output)))
