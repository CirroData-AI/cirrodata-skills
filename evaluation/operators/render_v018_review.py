"""Render evaluator source drafts for human review, without prediction rankings."""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def render(output):
    packet_path=ROOT/'evaluation/global-investigation-labels-v4/review-packet.json'
    raw=packet_path.read_bytes();packet=json.loads(raw)
    lines=['# 0.18.0 逐例职责审查材料','',
        '审查人：kingstar158；状态：待审。',
        '审查包 SHA-256：`'+hashlib.sha256(raw).hexdigest()+'`。','',
        '本页提供冻结输入和准确源码片段，不展示预测排名。片段由看过预测的分析者挑选，',
        '审查者应核实完整上下文、反证和必要职责文件组，不能只凭摘录存在就确认根因。',
        '可以在当前对话逐例回复结论，或将结论填写到 review-form.md 后告知。','',
        '建议回复：`案例编号；支持/驳回/证据不足/基线不适用；必要职责文件组；反证/理由；参与情况`。','',
        '全部支持草案也仍保留草案中的不确定性和运行限制。标签审批不授予 Executor 或发布权限。','']
    input_paths={}
    for name in ('global-investigation-v1','global-investigation-v2'):
        lock=json.loads((ROOT/'evaluation'/name/'input-lock.json').read_bytes())
        input_paths.update({c['case_id']:ROOT/'evaluation'/name/c['input'] for c in lock['cases']})
    for case in packet['cases']:
        path=input_paths[case['case_id']]
        if hashlib.sha256(path.read_bytes()).hexdigest()!=case['input_sha256']:
            raise ValueError('frozen input drift')
        lines += ['## '+case['case_id'],'',
            '临时主领域：'+case['provisional_primary_domain']+'；准确基线：`'+case['baseline_commit']+'`。','',
            '冻结输入（SHA-256 `'+case['input_sha256']+'`）：','',
            '~~~yaml',path.read_text().rstrip(),'~~~','',
            '职责草案：'+case['finding'],'', '待核实：'+case['next_action'],'']
        for cite in case['citations']:
            if hashlib.sha256(cite['excerpt'].encode()).hexdigest()!=cite['excerpt_sha256']:
                raise ValueError('citation drift')
            url='https://github.com/apache/doris/blob/'+case['baseline_commit']+'/'+cite['path']+'#L'+str(cite['start_line'])
            lines += ['['+cite['path']+':'+str(cite['start_line'])+']('+url+')',
                '；证据类型：'+cite['role']+'；blob `'+cite['blob_id']+'`。','',cite['claim'],'',
                '~~~',cite['excerpt'].rstrip(),'~~~','']
        lines += ['审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。','']
    with output.open('x') as handle:handle.write('\n'.join(lines).rstrip()+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();render(args.output)
