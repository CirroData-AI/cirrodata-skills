"""Source-only evaluator follow-up. Never a routing rule or prediction input."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
FE = 'fe/fe-core/src/main/java/org/apache/doris/'

# Analyst-selected citations AFTER prediction. They must never be credited as
# autonomous discoveries or independently approved labels.
SPECS = {
 'issue-51008-distribution-column-length': {
  'gaps':['entry_to_implementation_relation_missing','runtime_fixture_incomplete'],
  'finding':'MODIFY COLUMN 的 VARCHAR 长度路径可进入 light schema change；另有 distribution 检查。需追踪轻量路径是否到达该检查，不能只见拒绝代码就认定已修复。',
  'next':'核验轻量/非轻量分流与分布列检查可达性；补完整建表及 light_schema_change 配置。',
  'citations':[
   ['alter/SchemaChangeHandler.java',628,650,'support','VARCHAR length modification selects light schema change.'],
   ['alter/SchemaChangeHandler.java',1605,1630,'counterevidence','A distribution-column rejection exists; its path applicability must be established.']]},
 'issue-51168-create-view-analysis': {
  'gaps':['entry_to_implementation_relation_missing','non_executable_reproduction'],
  'finding':'BaseViewInfo 调用分析器并遍历计划生成 SQL 替换映射；聚合表达式会访问 SlotDealer。当前 reproduction.sql 是描述而非可执行 SQL，不能证明 qualifier 缺陷。',
  'next':'追踪 SlotDealer、CTE/alias 与替换位置；需要完整 CREATE VIEW/查询 SQL 才能确认实际错误。',
  'citations':[
   ['nereids/trees/plans/commands/info/BaseViewInfo.java',103,118,'support','Analysis feeds a plan visitor that populates SQL replacement positions.'],
   ['nereids/trees/plans/commands/info/BaseViewInfo.java',299,316,'support','Aggregate group/output expressions are visited, while LogicalView traversal stops.'],
   ['nereids/trees/plans/commands/info/BaseViewInfo.java',128,139,'limitation','Replacement consumes recorded ranges; this alone does not establish incorrect qualifiers.']]},
 'issue-51188-mysql-local-infile': {
  'gaps':['protocol_to_implementation_relation_missing','runtime_interleaving_unverified'],
  'finding':'LOCAL_FILE 分派到 MysqlLoadManager；异步接收和异常排空都读取 MysqlChannel。现有排空代码是反证，不能把旧问题描述当作当前竞态已证实。',
  'next':'核验异步读与异常排空的互斥/完成条件；运行验证前需客户端版本、建表分区、数据生成方法及失败日志。',
  'citations':[
   ['qe/StmtExecutor.java',3143,3156,'support','LOCAL_FILE dispatch invokes MysqlLoadManager.'],
   ['load/loadv2/MysqlLoadManager.java',317,338,'support','Background reader consumes packets and marks completion.'],
   ['load/loadv2/MysqlLoadManager.java',207,225,'counterevidence','Error handling already drains client packets; race behavior is not proved by text.']]},
 'issue-60213-cloud-restore-state': {
  'gaps':['state_persistence_relation_missing','baseline_applicability_unverified'],
  'finding':'CloudRestoreJob 接收 reserveReplica；RestoreJob 已保存属性并在两条反序列化路径回读。当前基线缺陷是否存在需先核实。',
  'next':'追踪 cloud resetPartition/resetTablet 与继承字段；对照准确失败版本、备份属性和重启前后元数据。',
  'citations':[
   ['backup/BackupHandler.java',612,620,'support','Cloud-mode restore passes reserveReplica into CloudRestoreJob.'],
   ['backup/RestoreJob.java',240,258,'counterevidence','Constructor stores reserveReplica and its persistent property.'],
   ['backup/RestoreJob.java',2784,2805,'counterevidence','Binary and Gson recovery restore reserveReplica from properties.'],
   ['cloud/backup/CloudRestoreJob.java',312,324,'support','Cloud partition reset delegates to superclass before converting partition type.']]},
 'issue-66419-mysql-load-reserved-identifier': {
  'gaps':['protocol_to_implementation_relation_missing','cross_version_runtime_unverified'],
  'finding':'getColumns 拼接字段名并对映射表达式去除反引号，结果写入 Stream Load columns header；是值得审查的序列化边界，不足以断言只改该文件。',
  'next':'追踪解析后字段名/转义及下游 header parser；原报告为 4.0.2，3.1 只做职责导航，不能声称运行复现。',
  'citations':[
   ['load/loadv2/MysqlLoadManager.java',271,287,'support','Field names are joined; mapping SQL has backticks removed.'],
   ['load/loadv2/MysqlLoadManager.java',399,403,'support','Serialized columns are written into the HTTP header.']]},
}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build(repo: Path, output: Path):
    archive = ROOT/'evaluation/evidence/0.18.0/clean-a4e2b9e-v2'
    lock_path = ROOT/'evaluation/global-investigation-v1/input-lock.json'
    lock = json.loads(lock_path.read_bytes())
    summary = json.loads((archive/'summary.json').read_bytes())
    prior = {c['case_id']:c for c in summary['cases']}
    baseline = '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
    def git(*args):
        return subprocess.check_output(['git','-C',str(repo),*args])
    assert git('rev-parse','HEAD').decode().strip() == baseline
    assert not git('status','--porcelain','--untracked-files=all')
    cases = []
    for case in lock['cases']:
        cid = case['case_id']; prediction = prior[cid]
        assert prediction['input_sha256'] == case['sha256']
        assert prediction['baseline_commit'] == case['baseline_commit']
        path = archive/(cid+'.report.json')
        assert digest(path) == prediction['report_sha256']
        frozen_report = json.loads(path.read_bytes())
        budget = frozen_report['budget']
        spec = SPECS.get(cid)
        citations = []
        if spec:
            assert case['baseline_commit'] == baseline
            for relative,start,end,role,claim in spec['citations']:
                source = FE + relative
                blob = git('rev-parse',baseline+':'+source).decode().strip()
                raw = git('cat-file','blob',blob)
                lines = raw.decode().splitlines(keepends=True)
                assert 1 <= start <= end <= len(lines)
                excerpt = ''.join(lines[start-1:end])
                citations.append({'path':source,'blob_id':blob,'start_line':start,'end_line':end,
                    'excerpt':excerpt,'excerpt_sha256':hashlib.sha256(excerpt.encode()).hexdigest(),
                    'role':role,'claim':claim,'discovery':'post_prediction_analyst_selected'})
        gaps = spec['gaps'] if spec else ['responsibility_not_independently_reviewed','unrelated_context_not_reviewed']
        gaps = list(gaps)
        if budget.get('hit_limit_terms'):
            gaps.append('broad_terms_skipped_by_budget')
        if budget.get('inspection_deferred'):
            gaps.append('source_inspection_deferred_by_budget')
        if cid == 'development-69490-41-v1':
            gaps = gaps + ['baseline_inapplicable_for_repair']
        cases.append({'case_id':cid,'baseline_commit':case['baseline_commit'],'input_sha256':case['sha256'],
            'prediction_sha256':digest(path),'original_status':prediction['status'],
            'gap_types':gaps,'source_review_status':'analyst_draft' if spec else 'pending',
            'original_retrieval_observations':{'direct_terms':frozen_report['problem_features']['direct_terms'],
                'broad_terms':frozen_report.get('broad_terms',[]),
                'inspection_deferred':budget.get('inspection_deferred',[]),
                'selected_paths':[f['path'] for f in frozen_report['files']]},
            'finding':spec['finding'] if spec else '词法线索尚未完成职责和反证审查；不得转为根因标签。',
            'next_action':spec['next'] if spec else '独立核验候选职责、必要 companion、无关文件和基线适用性。',
            'citations':citations,'independent_review':False,'prediction_visible_to_analyst':True,
            'human_approved':False,'metric_eligible':False,'root_cause_confirmed':False})
    assert not git('status','--porcelain','--untracked-files=all')
    result = {'format':'investigation-followup-draft/v1','prediction_input':False,'historical_patch_used':False,
        'input_lock_sha256':digest(lock_path),'prediction_control_commit':summary['control_commit'],
        'status':'blocked_pending_independent_review','allowed_files':[],'allowed_test_files':[],
        'automatic_mutation_authorized':False,'responsibility_recall':None,'unrelated_context_fraction':None,
        'cases':cases}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x') as handle:
        json.dump(result,handle,indent=2,ensure_ascii=False); handle.write('\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    build(args.repo,args.output)
