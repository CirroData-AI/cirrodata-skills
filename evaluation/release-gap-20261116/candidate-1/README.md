# R1候选1：未通过进展门槛，保留后撤回

准确验证提交b341d99，行为提交db859ef，测试专用修订1次。1104项全量测试及工程门禁通过，固定开发集仍6/9，旧6例保留；噪声上界47/96未满足<=46/96。

按锁定条件停止，不进入第二候选；活动产品回到d5cadfc0。实现保存在source与implementation.patch；原测试失败及两次预测在checks/与revisions/中保存。重新运行score.py时导入冻结候选代码，只核对已有结果，不覆盖比较文件。frozen-candidate.bundle保存两个准确提交，依赖已推送的d5cadfc0。旧临时control不存在时，可在具有d5cadfc0的独立clone中fetch该bundle的HEAD并checkout b341d99，按candidate.json核对文件哈希后仅更新本地运行路径；不能用活动基线的角色规则重评新预测。

详见decision.json、remaining-diagnosis.json、comparison.json、retry-costs.json和active-base-restoration.json。新旧两个版本的20例文件及记录源码检查量一致；完整初始流程执行40次，不隐藏重跑成本。此候选未进入正式发布验收。
