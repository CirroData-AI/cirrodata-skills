"""Build source-only review cards and an installed-wheel human trial kit; no predictions."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def save(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def copy(src,dst):dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)

def build():
 out=HERE/'packet';out.mkdir()
 source_bytes=0;source_files=[]
 def source(repo,baseline,path,destination,blob=None):
  nonlocal source_bytes
  actual=subprocess.check_output(['git','--no-replace-objects','-C',repo,'rev-parse',baseline+':'+path],text=True).strip()
  if blob is not None:assert actual==blob
  raw=subprocess.check_output(['git','--no-replace-objects','-C',repo,'cat-file','blob',actual])
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==actual
  assert len(raw)<=4194304
  file=destination/path;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(raw)
  source_bytes+=len(raw);source_files.append({'path':path,'blob_id':actual,'bytes':len(raw),'packet_path':str(file.relative_to(out)),'sha256':sha(file)})
  return str(file.relative_to(destination))
 from cirrodata_skills.index_binding import validate_index
 tasks=load(ROOT/'evaluation/evolution-20261116/s3-summary/task-config.json')['tasks']
 # E5 deliberately receives inputs only, no old ranking, verdict or responsibility answers.
 trial=out/'E5-trial';trial.mkdir()
 taskrows=[];index_bytes=0
 for row in tasks:
  src=Path(row['input']);assert sha(src)==row['input_sha256']
  relative=Path('inputs')/row['case_id']/src.name;copy(src,trial/relative)
  binding=validate_index(Path(row['repo']),Path(row['index']),row['baseline'])
  index_bytes+=sum((Path(row['index'])/name).stat().st_size for name in binding['index_files_sha256'])
  description=yaml.safe_load(src.read_bytes())['description']
  taskrows.append({**{k:row[k] for k in ('case_id','baseline','repo','index','input_sha256')},'input':str(relative),'query':description,'index_binding':binding})
 artifact=ROOT/'evaluation/f345-navigation-20261117/package/dist';manifest=load(artifact/'release-manifest.json')
 wheel=next(artifact.glob('*.whl'));assert manifest['artifacts'][0]['sha256']==sha(wheel)
 copy(wheel,trial/wheel.name);copy(artifact/'release-manifest.json',trial/'release-manifest.json')
 copy(ROOT/'evaluation/independent_trial.py',trial/'trial.py')
 save(trial/'operator.template.json',{'name':None,'source':'explicit_human_response','participated_in_rule_changes':None,
  'participated_in_case_localization':None,'materials_already_seen':[],'declared_at_utc':None})
 save(trial/'reflection.template.json',{'operator':None,'conclusion':None,'supported':None,'counterevidence':None,
  'competing_explanations':None,'stop_reason':None,'human_minutes':None,'manual_interventions':[],
  'usefulness':None,'finished_at_utc':None})
 (trial/'README.md').write_text('''# 三任务本地只读使用验证（请先于E3/E4审查执行）

由未参与本轮规则修改或本例定位的真实独立操作者执行。填写operator.template.json另存到自己的目录，披露已经见过的材料；不要把null自动填为false。三例是历史开发任务，不声明未见迁移。若同一人还审E3/E4，请先完成本目录试用，再打开审查材料。

本包绑定当前机器的准确源码／索引路径；换机器时应由工程侧重新核验相同commit/tree与索引并另存新包，不能直接修改哈希跳过检查。\n\n使用工程虚拟环境Python，或有运行依赖的本地Python（不需要模型服务、Doris启动或网络）。trial.py会离线安装本目录准确wheel，通过已有公开CLI操作。每个case只启动一次，最多4次片段尝试，失败也占次数；保持首轮11文件/12词/64检查/64KiB单blob/256KiB总量。人工以45分钟/例为停止点，达到限制就记录不足或blocked，不换run追加尝试。原始命令、输出、失败、时间和读取账本均保存。

启动一例（case依次为historical-auth-61631-v1、development-68716-41-v1、development-69490-41-v1）：

```sh
python trial.py start --packet . --case CASE_ID --operator /absolute/path/operator.json --output /absolute/path/new-session
python trial.py invoke --session /absolute/path/new-session --operation status
```

查看生成问题后自主选proposal ID，保留支持、反证和竞争解释；不要固定选第一个。下面操作复用原工具，不会自动选择或填写判断：

```sh
python trial.py invoke --session SESSION --operation prepare --proposal-id PROPOSAL_ID
python trial.py invoke --session SESSION --operation action --request GENERATED_ACTION_JSON
python trial.py invoke --session SESSION --operation read --request GENERATED_FRAGMENTS_JSON
python trial.py invoke --session SESSION --operation action --request YOUR_ASSESSMENT_JSON --parent-sha256 ACTION_PARENT
```

从返回的status中取准确父哈希：有已有行动/片段时，对action/read分别传对应的--parent-sha256。请求必须在该session的workspace/inputs/CASE_ID中。读完后由你填写assessment，引用返回fragment_report_sha256并写实际支持/反证或inconclusive；无法继续就用terminate_reason终止待办。状态入口会提供准确模板。已有证据不足或基线不适用也是可保留结果，不以猜测补齐。

另存reflection.template.json，写实际有用/无用之处、引用的action序号或片段哈希、竞争解释、停止原因、人工分钟数和干预。最后：

```sh
python trial.py export --session SESSION --reflection YOUR_REFLECTION_JSON
```

回传该session目录（包含export.json、operator/reflection、commands及workspace读证据账本），或其仅结果归档路径。不要加入私有职责标签、密码或环境变量。导出不等于正式质量批准，独立审查仍须判断这些证据是否有用；不把后续调查追记首轮命中。
''')
 files={str(p.relative_to(trial)):sha(p) for p in trial.rglob('*') if p.is_file()}
 save(trial/'packet.json',{'format':'independent-local-trial-packet/v1','candidate_commit':manifest['source_commit'],
  'wheel':wheel.name,'wheel_sha256':sha(wheel),'tasks':taskrows,'fragment_attempts_max':4,'human_minutes_stop_per_case':45,
  'first_pass_limits':{'max_files':11,'max_terms':12,'max_inspected_files':64,'max_blob_bytes':65536,'max_source_bytes':262144},
  'files_sha256':files,'results':'not_executed','private_answers_included':False,'release_ready':False})
 reviews=out/'E3-E4-review';reviews.mkdir()
 cards=['# E3/E4独立审查任务（若兼任E5操作者，请先做E5）','','只判断下面材料，不看原预测排名。普通文字回复即可，不需要人工复制哈希或填写JSON；工程侧按原文登记。每份回复写审查者、UTC时间，以及是否参与该例定位、规则修改、分类前是否看过排名。没有证据可以答证据不足。私有职责标签不回传。','']
 requests=[]
 for cid,repo in [('issue-50939-numeric-date-cast','/Users/kingstar158/workspace/doris/v018-baselines/src-31'),('community-68714-v1','/Users/kingstar158/workspace/doris/v018-baselines/src-41')]:
  folder=ROOT/'evaluation/f1-cross-file-20261117/review'/cid;req=load(folder/'request.json');dest=reviews/cid
  copy(folder/req['input']['path'],dest/'input.yaml')
  cards+=['## '+cid,'','先读input.yaml与完整准确源码，逐项回复“文件名；相关／无关／证据不足；源码理由”。不重新判断必要职责，不授予编辑或测试资格。','']
  for item in req['items']:
   file=source(repo,req['baseline_commit'],item['path'],dest/'source',item['blob_id'])
   cards+=['- ['+item['path']+']('+cid+'/source/'+file+')']
  copy(folder/'return-template.json',HERE/'engineering-templates'/(cid+'.json'))
  requests.append({'kind':'context','case_id':cid,'path':str((folder/'request.json').relative_to(ROOT)),'sha256':sha(folder/'request.json')})
 # Four whole already-public source files are review preparation, never predictor cache.
 helper=reviews/'issue-64803-string-split-return';helper.mkdir()
 copy(ROOT/'evaluation/global-investigation-v1/inputs/issue-64803-string-split-return.yaml',helper/'input.yaml')
 base='7f5ba43de6c7f148e1dacdb7cb838394d2ec1537';repo='/Users/kingstar158/workspace/doris/v018-baselines/src-31'
 paths=['regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy',
  'regression-test/framework/src/main/groovy/org/apache/doris/regression/suite/Suite.groovy',
  'regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy',
  'regression-test/framework/src/main/groovy/org/apache/doris/regression/util/JdbcUtils.groovy']
 cards+=['## #64803后续helper／比较证据','','阅读input.yaml、下列完整源码和冻结片段。分别回复：上下文相关性；书写参数／执行／比较证据支持什么；仍缺哪些receiver、重载、JDBC、回调或缺陷覆盖证据。明确支持／反驳／证据不足及理由，不运行Doris，不把后续片段计入首轮命中。','']
 for path in paths:
  file=source(repo,base,path,helper/'source');cards+=['- ['+Path(path).name+'](issue-64803-string-split-return/source/'+file+')']
 for name,original in [('comparator','evaluation/h1-unbound-helper-20261117/independent-review-request.json'),('execution','evaluation/f345-navigation-20261117/independent-review-request.json')]:
  path=ROOT/original;req=load(path);fragment=load(ROOT/req['fragment']['path']);copy(ROOT/req['fragment']['path'],helper/(name+'-fragment.json'))
  template={'format':'followup-evidence-review-return/v1','request_sha256':sha(path),'reviewer':None,'source':'explicit_human_response',
   'independence':{k:None for k in ('participated_in_localization','participated_in_rule_changes','prediction_rankings_viewed_before_conclusion')},
   'reviewed_at_utc':None,**{k:req[k] for k in ('candidate_commit','case_id','baseline_commit','fragment')},'source_evidence':req['source'],
   'human_response':{'path':None,'sha256':None},'judgments':{k:{'conclusion':None,'reason':None} for k in ('context','written_evidence','defect_coverage')}}
  save(HERE/'engineering-templates'/(name+'.json'),template)
  requests.append({'kind':'followup','case_id':req['case_id'],'path':original,'sha256':sha(path)})
 cards+=['','比较器与新增执行片段在issue-64803-string-split-return目录。工程侧模板不需要审查者填写。回复可以保持不足／未确认，不强求支持。']
 (reviews/'README.md').write_text('\n'.join(cards)+'\n')
 save(out/'source-inventory.json',{'files':source_files,'Doris_Git_source_bytes':source_bytes,'purpose':'independent_review_preparation_not_predictor_or_trial_read','preflight_index_hash_bytes':index_bytes})
 save(HERE/'requests.json',{'requests':requests,'delivery':'prepared_locally_not_sent','actual_returns':0,'E5':'not_executed'})
 (out/'README.md').write_text('''# 请交给独立审查／试用操作者的任务包

如果同一位操作者承担全部任务，请按顺序：

1. 先按[E5实际使用说明](E5-trial/README.md)做三项只读调查，避免先看其他审查材料引入提示。只用本地Skills和已有Doris源码/索引，不启动Doris、不接外部模型服务。operator模板必须由真实操作者如实填写；未参与定位/规则修改才可作为独立使用。
2. 再按[E3/E4审查卡](E3-E4-review/README.md)查看四个新上下文文件和#64803证据链，用普通文字写结论、理由、UTC和参与情况。无需找旧材料、填JSON、抄哈希或发送私有职责答案。
3. 回传文字回复与E5会话结果目录路径。工程侧登记来源并重算；证据不足和未缩小问题都保留，不自动判通过。

本包不包含旧预测排名、历史职责标签或#62746私有目录。三任务仍是历史开发任务，不声明未见迁移；旧五项分类和#62746评分无需重做。首次命中仍8/9，四项上下文未返回前噪声上界36/84；正式版与rc1均不发布。
''')
 print(json.dumps({'packet':str(out),'source_bytes_for_review':source_bytes,'trial_predictions':0,'actual_reviews':0,'actual_use_trials':0}))
if __name__=='__main__':build()
