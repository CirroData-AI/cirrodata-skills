"""Assemble evaluator-only responsibility drafts; never manufacture approval."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
FE = 'fe/fe-core/src/main/java/org/apache/doris/'
LIT = FE+'nereids/trees/expressions/literal/'
SPECS = {
 'issue-50939-numeric-date-cast': ('BE scalar/execution',
  'DATE 字面量构造由 Literal 转换分派；只能确认候选职责，不能由单条 SQL 确定 FE 折叠或 BE 执行是真实失败路径。',
  '核实 decimal literal 的继承路径、DateLiteral 解析和关闭常量折叠后的对照；BE 主领域分类仍待独立确认。',
  [(LIT+'Literal.java',295,304,'support','DATE/DATEV2 conversion dispatches to date literal constructors.'),
   (LIT+'FractionalLiteral.java',22,34,'limitation','This baseline has no fractional-specific cast override here; inherited behavior must be followed.')]),
 'issue-51062-modulo-boundary': ('BE scalar/execution',
  'Modulo 显式拒绝最小有符号数除以 -1；标量与向量路径均调用该检查。调用路径与异常描述吻合，但参数类型提升仍待核验。',
  '独立核验 ResultType/输入类型及 NULL、零除数、pmod 共用边界，不把共用 helper 等同最小改动范围。',
  [('be/src/vec/functions/modulo.cpp',35,48,'support','Explicit minimum/-1 overflow exception.'),
   ('be/src/vec/functions/modulo.cpp',63,85,'support','Vector and scalar modulo call the guard.')]),
 'issue-64803-string-split-return': ('BE scalar/execution',
  '空字符串路径只写 array offset 后 continue，没有写空元素；常量/逐行分隔符两条路径都需覆盖。',
  '核验空分隔符、常量源列路径与返回数组元素 NULL 约定；缺少独立测试断言审查。',
  [('be/src/vec/functions/function_string.h',2268,2284,'support','Empty input adds only array offset in constant delimiter path.'),
   ('be/src/vec/functions/function_string.h',2326,2340,'support','Per-row delimiter path has analogous empty-input handling.')]),
 'issue-64828-integer-division-boundary': ('BE scalar/execution',
  'int_divide 注册连接 DivideIntegralImpl；向量路径用 libdivide、标量路径直接除法，仅显式处理零除数。不能用源码静态检查代替 SIGFPE 复现。',
  '分别审查 column/constant 和 row/row 路径、Int128 及 NULL 传播；需完整 boundary_values fixture。',
  [('be/src/vec/functions/int_div.cpp',30,38,'support','Function registration selects DivideIntegralImpl.'),
   ('be/src/vec/functions/int_div.h',33,65,'support','Vector libdivide and scalar arithmetic implement division with zero-divisor null flag.')]),
 'development-68716-41-v1': ('BE scalar/execution',
  'FE 按正向 split 处理分隔符，BE 负计数从右侧 rfind；重叠分隔符可走不同分割方向。跨层职责必须同时审查。',
  '独立确认预期语义、FE/BE 哪侧应改变；补零计数、重叠、超范围与 NULL 的最小断言。',
  [(FE+'nereids/trees/expressions/functions/executable/StringArithmetic.java',802,827,'support','FE splits left-to-right and selects suffix parts.'),
   ('be/src/exprs/function/function_string_search.cpp',505,535,'support','BE negative-count branch searches delimiters from the right.')]),
 'development-69490-41-v1': ('FE analysis/rewrite',
  '准确基线上 EXISTS LIMIT 0 被折叠；相关 OFFSET/IN LIMIT 有拒绝路径，支持保留基线不适用结论而非认定修复成功。',
  '独立审查基线不适用分项；原 master 问题若另换基线须新输入和首次预测，不改写此例。',
  [(FE+'nereids/rules/analysis/SubExprAnalyzer.java',91,100,'counterevidence','LIMIT zero handled; correlated offset rejected.'),
   (FE+'nereids/rules/analysis/SubExprAnalyzer.java',222,231,'counterevidence','Correlated LIMIT rejected by checkRootIsLimit.')]),
 'community-68714-v1': ('FE analysis/rewrite',
  'FractionalLiteral 对 Float/Double 使用 floatValue 判零；BE Float64 直接与零比较。源码支持精度收窄假设，但仍需独立标签与折叠调用链审查。',
  '核验 DoubleLiteral 到 FractionalLiteral 的实际分派、IF 隐式转换及 subnormal 值保留。',
  [(LIT+'FractionalLiteral.java',89,104,'support','Double is narrowed to float before boolean zero test.'),
   ('be/src/exprs/function/cast/cast_to_boolean.h',69,78,'counterevidence','BE Float64 boolean conversion compares its original value with zero.')]),
 'community-68722-v1': ('FE analysis/rewrite',
  'FE 经 value.toString 再构造 BigDecimal 后转 LARGEINT；BE 从浮点列调用 CastToInt::from_float。两条表示转换路径不同，尚不证明所有转换边界正确。',
  '追踪 from_float helper、精度/溢出/strict mode；独立确认数值语义和必要 companion。',
  [(LIT+'FractionalLiteral.java',48,71,'support','Decimal text conversion precedes LARGEINT construction.'),
   ('be/src/exprs/function/cast/cast_to_int.h',87,95,'support','BE float column delegates to CastToInt::from_float.')]),
}
DOMAINS = ['FE analysis/rewrite','BE scalar/execution','LOAD/protocol','storage/recovery','catalog/schema-change','auth/transaction']
BASE_DOMAINS = {'issue-51008-distribution-column-length':'catalog/schema-change',
 'issue-51168-create-view-analysis':'FE analysis/rewrite','issue-51188-mysql-local-infile':'LOAD/protocol',
 'issue-60213-cloud-restore-state':'storage/recovery','issue-66419-mysql-load-reserved-identifier':'LOAD/protocol',
 'community-68749-v1':'catalog/schema-change','community-69062-v1':'storage/recovery'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build(repos, output):
    def git(repo,*args):
        return subprocess.check_output(['git','-C',str(repo),*args])
    for baseline,repo in repos.items():
        if git(repo,'rev-parse','HEAD').decode().strip()!=baseline or git(repo,'status','--porcelain','--untracked-files=all'):
            raise ValueError('exact clean source checkout required')
    prior_path = ROOT/'evaluation/global-investigation-labels-v2/followup-draft.json'
    prior = json.loads(prior_path.read_bytes())
    old_path = ROOT/'evaluation/global-investigation-labels-v1/responsibility-review.json'
    old = {c['case_id']:c for c in json.loads(old_path.read_bytes())['cases']}
    packet = copy.deepcopy(prior)
    for case in packet['cases']:
        cid = case['case_id']; baseline = case['baseline_commit']; repo = repos[baseline]
        def citation(path,start,end,role,claim):
            blob = git(repo,'rev-parse',baseline+':'+path).decode().strip()
            lines = git(repo,'cat-file','blob',blob).decode().splitlines(keepends=True)
            if not 1 <= start <= end <= len(lines):
                raise ValueError(f'invalid source range: {path}:{start}-{end}, lines={len(lines)}')
            excerpt = ''.join(lines[start-1:end])
            return {'path':path,'blob_id':blob,'start_line':start,'end_line':end,'role':role,'claim':claim,
                    'excerpt':excerpt,'excerpt_sha256':hashlib.sha256(excerpt.encode()).hexdigest(),
                    'discovery':'post_prediction_analyst_selected'}
        if cid in SPECS:
            domain,finding,next_action,specs = SPECS[cid]
            case.update(finding=finding,next_action=next_action,citations=[citation(*s) for s in specs])
        else:
            domain = BASE_DOMAINS[cid]
            if not case['citations']:
                case['citations'] = [citation(c['path'],c['start_line'],c['end_line'],'support',c['claim']) for c in old[cid]['citations']]
                case['finding'] = '旧 v1 职责草案已重新核验准确 blob 与摘录；不是新增独立审查。'
                case['next_action'] = '独立审查旧草案职责、反证与运行前置条件，不能仅按源码引用批准根因。'
        # Reverify inherited citations rather than trusting previous draft metadata.
        for c in case['citations']:
            fresh = citation(c['path'],c['start_line'],c['end_line'],c['role'],c['claim'])
            if any(c[k]!=fresh[k] for k in ('blob_id','excerpt','excerpt_sha256')):
                raise ValueError('prior citation drift')
        case.update(source_review_status='analyst_draft',provisional_primary_domain=domain,
                    domain_independently_approved=False,independent_review=False,human_approved=False,
                    metric_eligible=False,root_cause_confirmed=False)
    packet.update(format='investigation-responsibility-review-packet/v1',prior_draft_sha256=sha(prior_path),
                  inherited_label_draft_sha256=sha(old_path))
    coverage = {'status':'blocked','classification':'provisional_not_qualification','approved_labels':0,
                'responsibility_recall':None,'unrelated_context_fraction':None,'domains':[]}
    for domain in DOMAINS:
        ids = [c['case_id'] for c in packet['cases'] if c['provisional_primary_domain']==domain]
        coverage['domains'].append({'domain':domain,'draft_case_ids':ids,'draft_count':len(ids),
                                   'approved_count':0,'draft_shortfall':max(0,2-len(ids)),'approved_shortfall':2})
    for baseline,repo in repos.items():
        if git(repo,'rev-parse','HEAD').decode().strip()!=baseline or git(repo,'status','--porcelain','--untracked-files=all'):
            raise ValueError('source changed during review')
    output.mkdir(parents=True,exist_ok=False)
    def write(name,value):
        (output/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    write('review-packet.json',packet)
    write('domain-coverage.json',coverage)
    write('independent-review-request.json',{'status':'pending_review','reviewer':'kingstar158',
      'reviewer_assignment_source':'explicit_user_reply','independence_attested':False,
      'approved':False,'packet_sha256':sha(output/'review-packet.json'),
      'required_case_ids':[c['case_id'] for c in packet['cases']],
      'required_checks':['source responsibility and call chain','counterevidence and baseline applicability',
                         'necessary companion and unrelated-path exclusions','domain classification',
                         'review independence and per-case signed decision'],
      'approval_authorizes_editing':False,'metric_eligible':False})

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--repo',action='append',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    build({item.split('=',1)[0]:Path(item.split('=',1)[1]) for item in args.repo},args.output)
