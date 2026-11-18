# 独立验证执行包：真实材料就位后直接运行与接收

[交给操作者的唯一入口](packet/README.md)。这次交付是可执行验证包与接收工具，不是独立审查／试用已完成。四项分类、两份helper证据请求以及三项真实使用仍等待独立人员实际执行；不要求用户寻找不存在的导出，也不需要人工填哈希或私有职责答案。

工具已用已验收wheel走通合成工程的安装、生成问题选择、读取、人工判断记录、恢复、结果导出与接收；15项测试通过（9项新工具测试＋6项既有接收测试）。合成试用不计入真实三任务，不作独立有效性结论。初次安装字节映射测试失败、修正及全部原始输出保留在checks，正式结果以status.json为准。

E3/E4审查卡已包含准确基线的完整源码与冻结片段，没有原预测排名；工程侧JSON转录模板另放engineering-templates，不交给人填哈希。对方按卡普通文字回复即可，工程侧将原文与转录各自保存，接收工具要求真实来源、UTC、独立参与披露和准确对象绑定。证据不足是有效结果，不转换为支持。示例收件命令：

```sh
python -m evaluation.independent_review_intake --root /ABS/REPO --request REL_REQUEST=SHA256 --result REL_ACTUAL_RESULT=SHA256 --output NEW_RECEIPT.json
python -m evaluation.independent_review_intake --root /ABS/REPO --noise-returns REL_REQUEST_RESULT_PAIRS=SHA256 --output NEW_NOISE.json
```

缺少--result只输出pending，空白模板不通过。噪声重算在新文件中一致消费F1/P2/F345同一事实，H1出现相同项或当前文件/blob漂移则拒绝快捷更新，要求完整配对重算；0d6317b/4b13e25与整体正式质量仍须E9统一消费，不把这个局部工具当作全部历史已评分。

E5包锁定旧三任务输入、准确源码/索引绑定与d20e7c7b的实际wheel。独立操作者先做E5，再读E3/E4或并行审查材料，披露既有暴露；不是held-out宣称。每例最多4次片段尝试（失败也占）、45分钟停止点，Git/缓存/摘录/失败、命令stdout/stderr/退出状态和人工反思完整保留。只操作原CLI，不调用Doris或外部模型，不自动选择线索/填写结论；每例开始后登记原session，不得用新run重置。若启动或执行失败，原session目录与异常同样回传，未完成不会计为成功使用。

```sh
python -m evaluation.independent_review_intake --root /ABS/REPO --packet REL_E5_PACKET=SHA256 --trial-directory REL_RETURNED_SESSION --output NEW_USE_RECEIPT.json
```

这里只校验实际导出的绑定与操作账本，结论是否有用仍由独立审查判断。失败／证据不足／未缩小问题原样保留，结果不能自动授予必要测试或发布资格。

F2另立[证据验证协议](f2-validation-protocol.json)：本轮检查差分helper证据及通用准入缺口；原首轮读取/测试准入不变，不再同条件调参。它不能解决134,535 B套件/131,392 B helper超原上限的问题，F2首轮修复仍未完成；任何真正的首轮读取/准入重设计须另定协议，不能把8/9追改为9/9。

并行E1/E2/E6/E7/E8的实际动作在[审查卡](packet/parallel-review/README.md)。六争议案例支持仍需职责替代组与必要测试，然后上下文及覆盖确认；历史缺失原件不能用后跑替代。旧五项分类和#62746评分不重做。

[远程CI预检](remote-ci-preflight.json)：联网身份有效，精确本地提交尚无远程run；原沙箱auth失败不当凭据失效。已备隔离分支codex/v018-validation-20261118，待用户按既定规则单独授权推送后运行现有Python3.10～3.14和package jobs，归档准确提交的真实日志。没有推送、tag或Release。整体质量、完整readiness与两角色新批准仍未齐；内部0.17-plan readiness不能解释为0.18只差签字。VERSION保持0.17.0，v1阈值与所有旧失败不改。

准备审查源码共338,478 B，属于独立审查材料准备，单列于source-inventory.json，不作为预测器／E5已读成本或预装缓存。真实独立返回与试用均0，没有重跑Doris开发集或启动Doris。状态见[status.json](status.json)。
