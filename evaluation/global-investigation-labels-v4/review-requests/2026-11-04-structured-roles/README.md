# 结构化职责补充：待审，不是批准

本包保留 17 次尝试，其中 11 例独立回应、9 例支持草案、2 例基线不适用、6 例参与者意见。
只为已独立支持的 9 例准备具体角色补充表，不将引用或预测文件自动转成必要职责标签。
#51008 / #51188 的另一轮独立复核仍见[两例请求](../2026-11-04-gaotianpeng-two-case/README.md)，
本包没有代填或代签这两例，也没有把其余四例参与者意见改为独立审核。

- [review-form.md](review-form.md)：可另存后补充，包含必要组/companion/只读角色与逐项上下文分类。
- [worklist.json](worklist.json)：原始输入、契约、预测哈希及未填结构化模板；全部批准字段为 null。
- [prediction-context-manifest.json](prediction-context-manifest.json)：绑定干净 758b02e 的 17 份报告、契约和归档问题输入。

worklist SHA-256：`100de57a3de65029c0d3194c4a260ef97213c61e4e56b6d24668a3228fa71bc3`。
manifest SHA-256：`3937ae37af1275c87e43edd75faa1df0f9b9d0c61981a458314a4848d7abe5e7`。

这不是新的调查结果，亦非最新代码的提交绑定回放。输入和既有预测均未重写。
既有源码引用由看过预测的分析者整理，继续保留 assisted 标记；不用于 held-out 声明。
引用列表不表示已确认必要职责，路径排序不表示推荐次序。

## 复核与消费

先由既有独立审查者根据源码核实九例具体角色；不确定填 unknown，允许驳回或改为证据不足，
不要求为了指标支持草案。对字段的确认与先前独立身份确认分开，不反复要求未改变的独立性声明。
表单返回后在明确的准确干净 checkout 核对路径/blob，生成精确角色 payload 后请审查者确认其哈希。
将新确认追加到新文件，不覆盖旧意见。再由 `evaluation.review_consumption` 消费。

当前所列 context 是单个 758b02e arm；原始对照及未来正式 arm 的路径也必须分别完整分类，
否则不能计算无关上下文比例，不能用未标注项当作相关项或从分母移除。
有标签才能开展质量计算；六领域、规则外问题族及跨层资格仍需单独核销，不能用表单数量替代。
本包不提供新的编辑、运行或发布许可。

## 重新生成

从仓库根目录运行；输出到标准输出，不修改任何输入或旧归档：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.review_worklist \
  --packet-root evaluation/global-investigation-labels-v4 \
  --summary evaluation/global-investigation-labels-v4/review-submissions/2026-11-04-summary-v4.json \
  --summary-sha256 540d41a809e12909ba6db05dff88072accc3aaadd3852a57b16e2147ac51af83 \
  --prediction-root evaluation/evidence/0.18.0/clean-758b02e-v1/investigation \
  --manifest evaluation/global-investigation-labels-v4/review-requests/2026-11-04-structured-roles/prediction-context-manifest.json \
  --manifest-sha256 3937ae37af1275c87e43edd75faa1df0f9b9d0c61981a458314a4848d7abe5e7
```

运行契约哈希与原始问题输入哈希分别校验；不会跟随归档中旧机器的绝对路径。
拒收遗漏尝试、哈希/基线/run 漂移、非空权限、重复/危险路径及越界或 symlink 读取。
