"""Append evaluator review assets after preserving their first predictions."""
import argparse,copy,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
FE='fe/fe-core/src/main/java/org/apache/doris/'

def build(repo,output):
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 def git(*args):return subprocess.check_output(['git','-C',str(repo),*args])
 baseline='7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
 if git('rev-parse','HEAD').decode().strip()!=baseline or git('status','--porcelain','--untracked-files=all'):
  raise ValueError('exact clean baseline required')
 prior_path=ROOT/'evaluation/global-investigation-labels-v3/review-packet.json'
 packet=copy.deepcopy(json.loads(prior_path.read_bytes()))
 lock_path=ROOT/'evaluation/global-investigation-v2/input-lock.json'
 lock=json.loads(lock_path.read_bytes())
 archive=ROOT/'evaluation/evidence/0.18.0/auth-transaction-first-5211c4b-v1'
 specs={
 'community-66024-v1':('input_route_mismatch',
   '路由包含 namespaces 段，首次输入未包含；实际方法计算过滤列表，却返回原列表。职责草案可核验，但首次请求尚不能证明可执行复现。',
   [('httpv2/rest/MetaInfoAction.java',86,93,'limitation','Actual mapping includes namespaces and an inherited namespace parameter.'),
    ('httpv2/rest/MetaInfoAction.java',108,122,'support','Filtered and original database lists are distinct; response uses the original list.')]),
 'community-55729-v1':('error_already_handled_on_baseline',
   '当前基线将 txnId 声明为 Long，并在未知标签时抛正常 AnalysisException；保留历史缺陷作为职责/适用性案例，不能宣称本版修复 NPE。',
   [('qe/ShowExecutor.java',2682,2705,'counterevidence','Current baseline checks a missing label result for null before use.')])}
 for entry in lock['cases']:
  cid=entry['case_id'];status,finding,cites=specs[cid]
  citations=[]
  for relative,start,end,role,claim in cites:
   path=FE+relative;blob=git('rev-parse',baseline+':'+path).decode().strip()
   lines=git('cat-file','blob',blob).decode().splitlines(keepends=True)
   if not 1<=start<=end<=len(lines):raise ValueError('invalid range')
   excerpt=''.join(lines[start-1:end])
   citations.append({'path':path,'blob_id':blob,'start_line':start,'end_line':end,'role':role,'claim':claim,
    'excerpt':excerpt,'excerpt_sha256':hashlib.sha256(excerpt.encode()).hexdigest(),'discovery':'post_prediction_analyst_selected'})
  report_path=archive/(cid+'.report.json');report=json.loads(report_path.read_bytes())
  packet['cases'].append({'case_id':cid,'baseline_commit':baseline,'input_sha256':entry['sha256'],
   'prediction_sha256':sha(report_path),'original_status':report['status'],'source_review_status':'analyst_draft',
   'finding':finding,'next_action':'独立核验职责与基线适用性；需要修订复现时另冻输入，不追认首次预测。',
   'citations':citations,'runtime_applicability':status,'gap_types':[status,'independent_review_pending'],
   'provisional_primary_domain':'auth/transaction','domain_independently_approved':False,
   'independent_review':False,'prediction_visible_to_analyst':True,'human_approved':False,
   'metric_eligible':False,'root_cause_confirmed':False})
 packet.update(format='investigation-responsibility-review-packet/v2',prior_packet_sha256=sha(prior_path),
  extension_input_lock_sha256=sha(lock_path),responsibility_recall=None,unrelated_context_fraction=None)
 if git('status','--porcelain','--untracked-files=all'):raise ValueError('source drift')
 output.mkdir(parents=True,exist_ok=False)
 def write(name,value):(output/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
 write('review-packet.json',packet)
 write('independent-review-request.json',{'status':'pending_review','reviewer':'kingstar158',
  'reviewer_assignment_source':'explicit_user_reply','independence_attested':False,'approved':False,
  'packet_sha256':sha(output/'review-packet.json'),'required_case_ids':[c['case_id'] for c in packet['cases']],
  'approval_authorizes_editing':False,'metric_eligible':False,
  'required_checks':['per-case responsibility and companion paths','counterevidence and baseline applicability',
   'domain classification and unrelated paths','review independence; known development exposure']})
 coverage=[]
 for domain in ('FE analysis/rewrite','BE scalar/execution','LOAD/protocol','storage/recovery','catalog/schema-change','auth/transaction'):
  cases=[c for c in packet['cases'] if c['provisional_primary_domain']==domain]
  coverage.append({'domain':domain,'draft_case_ids':[c['case_id'] for c in cases],'draft_count':len(cases),
                   'approved_count':0,'runtime_or_fixture_limitations':[c['case_id'] for c in cases if c.get('runtime_applicability')],
                   'qualification_status':'pending_independent_review'})
 write('domain-coverage.json',{'status':'blocked','classification':'provisional_assets_not_qualification',
   'cases':17,'approved_labels':0,'domains':coverage,'responsibility_recall':None,'unrelated_context_fraction':None})

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--repo',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args();build(args.repo,args.output)
