# 三任务本地只读使用验证（请先于E3/E4审查执行）

由未参与本轮规则修改或本例定位的真实独立操作者执行。填写operator.template.json另存到自己的目录，披露已经见过的材料；不要把null自动填为false。三例是历史开发任务，不声明未见迁移。若同一人还审E3/E4，请先完成本目录试用，再打开审查材料。

本包绑定当前机器的准确源码／索引路径；换机器时应由工程侧重新核验相同commit/tree与索引并另存新包，不能直接修改哈希跳过检查。

使用工程虚拟环境Python，或有运行依赖的本地Python（不需要模型服务、Doris启动或网络）。trial.py会离线安装本目录准确wheel，通过已有公开CLI操作。每个case只启动一次，最多4次片段尝试，失败也占次数；保持首轮11文件/12词/64检查/64KiB单blob/256KiB总量。人工以45分钟/例为停止点，达到限制就记录不足或blocked，不换run追加尝试。原始命令、输出、失败、时间和读取账本均保存。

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
