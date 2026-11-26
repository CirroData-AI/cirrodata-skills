# v0.4.0-rc3 Context/Manifest 源码定位收敛

## 问题

自然语言 issue 可能给出明确的操作符语义，却不包含源码符号形式。例如 `signed modulo`
语义明确，但旧路由只把 `mod(...)` 识别为高置信度标识符。通用边界常量
`INT32_MIN` 因此可能让无关测试获得更高排名，最终生成没有生产文件的
`investigation_only` manifest。

## 范围

rc3 只增加受控的语义操作符别名与一致的 Context/Manifest 消费规则：

- `modulo`、`modulus`、`remainder` 映射到仓库常见的 `modulo`/`mod` 标识符；
- `INT32_MIN` 一类通用数值边界常量只作为普通相关词，不获得精确文件授权权重；
- Context Pack 使用别名定位实现和直接相关测试；
- Patch Manifest 使用同一别名约束短标识符文件名，不能扩大到任意包含 `mod` 文本的文件；
- 同时命中 `modulo` 与短别名 `mod` 时优先保留长语义命名文件，跨层 `Mod` 文件只作为 review context；
- 保留 manifest 白名单、Candidate 来源隔离和人工 executor token；
- 不硬编码 issue 编号、Doris 文件路径或历史修复。

## 停止条件

只有生产文件达到高置信度且相关测试通过现有筛选时才生成 `patch_manifest`。没有满足条件时
仍输出 `investigation_only`，Candidate 不得自行扩张文件范围。

## 验收

1. 自然语言 modulo 查询将 `be/src/vec/functions/modulo.cpp` 排在通用整数边界测试之前。
2. Manifest 只授权命名匹配的 modulo 实现，并将无关生产文件保留为 review context。
3. 既有短 callable、FE/BE 隔离、测试聚焦和发布门禁测试全部通过。
4. 在干净 branch-3.1 worktree 上创建新的 51062 v6，不复用 v5 Candidate。
