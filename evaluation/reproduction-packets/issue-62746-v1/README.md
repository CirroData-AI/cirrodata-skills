# #62746 环境持有者复现任务包

此包只准备任务，不启动 Doris，不自动判定复现成功，不包含独立职责标签。接收方：持有隔离 Doris 测试环境的执行者。独立审查方：gaotianpeng。准备日期：2026-11-15。

## 1. 先确认实际构建

指定基线：

- 发布标签：`4.0.2-rc02`
- commit：`30d2df045941c55c57ce7cc67314d06216b1a9de`
- tree：`24c03ad428daeb86602489e5d8df1902de89e43d`
- 原报告：[apache/doris#62746](https://github.com/apache/doris/issues/62746)，本包 `original-issue.body.md` 为已冻结正文。

请填写 `build-provenance.json`（脚本会从模板复制）：

- 镜像部署：各 FE/BE 的实际镜像 digest，加上该镜像对应指定源码的构建记录；仅标签名/digest 本身不能证明源码对应关系。
- 源码部署：`git rev-parse HEAD`、`git rev-parse 'HEAD^{tree}'`、`git status --porcelain` 原始输出，构建命令、构建日志、部署 FE artifact 和 BE 二进制哈希，以及部署产物与构建产物对应证据。
- 每个实际参与执行的 FE/BE 都要记录，混合构建不能隐去。`SELECT VERSION()` 可能只有 MySQL 协议版本，不能替代构建证据。

无准确构建时回传 `setup_blocked` 与缺项，不拿最新 4.0 或其他版本替代。无法查询集群版本元数据时保留权限错误，由运维提供版本证明，不自动扩大权限。

## 2. 在现有隔离环境执行

需要 Python 3 和 MySQL CLI；已有 Doris FE/BE，执行者有新建测试数据库、表、过程和读写权限。脚本会建一个新的唯一命名数据库，不复用/删除现有库；不会设置全局配置、重启服务或清理数据。测试数据不是生产数据。

先在包目录检查与预览：

```sh
shasum -a 256 -c SHA256SUMS
python3 collect.py > preview.sql
```

预览可写在包外；若在包内生成 preview.sql，分发时不要将它当作原始包文件。预览不连接数据库。

执行者在包外准备本地凭据文件，例如 `/secure/doris-repro.cnf`，权限设为仅本人可读。内容为 `[client]` 段的 `host`、`port`、`user`、`password`，必要时添加本环境 TLS 配置。**不要回传此文件、密码或连接密钥**。脚本不读取/复制凭据内容、不在命令行放密码；回传 argv 中会记录凭据文件路径。

```sh
python3 collect.py --execute \
  --defaults-extra-file /secure/doris-repro.cnf \
  --out /absolute/path/62746-run-001
```

每个步骤一个新的连接，均显式设置 `enable_insert_strict=true` 和 `sql_mode='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES'`。过程是否继承调用者会话设置仍属于待观测事实，不通过修改全局设置“修好”复现。提供语句文本、stdout、stderr、客户端退出码和 UTC 时间；不用 `--force`，因此必要前置语句失败不会被隐藏。直接溢出 INSERT / CALL 的非零退出码会保留并继续查询数据；连接错误同样不能误判为预期溢出。

超时会停止主流程，客户端被终止并不保证服务端语句停止；执行者需检查并保留服务端状态。修改 SQL/配置另开运行目录，保存修改原因和差异，禁止覆盖第一次失败。脚本输出目录已存在时拒绝执行。

## 3. SQL 来源与步骤

| 步骤/内容 | 来源 |
| --- | --- |
| `sid DECIMAL(10,0)`、溢出值 `10000000000`、BIGINT 变量及两条过程体语句 | 原报告；过程体语句逐字保留 |
| `enable_insert_strict`、`sql_mode` | 原报告 |
| `CALL proc_test()` | 原报告 |
| 完整 DDL：`id INT NOT NULL`、`sid NOT NULL`、DUPLICATE KEY、单 bucket、单副本 | 为使片段可运行新增；原报告未给完整 DDL，影响由审查者判断 |
| 新库名、`CREATE PROCEDURE … BEGIN … END`、客户端 DELIMITER | 为使片段可运行新增 |
| 合法值 `9999999999`、id=0 的正对照 | 新增，验证正常写入路径可用 |
| 直接 INSERT 使用 id=2，过程保持原报告 id=1 | 新增直接写入完整语句，区分两条路径 |
| 前后查询、客户端 `ROW_COUNT()`、版本和会话采集 | 新增观测；`ROW_COUNT()` 不等同于过程内部 INSERT 的计数 |

顺序：建库 → 建表 → 合法值正对照 → 查询 → 直接溢出 INSERT → 查询 → 建过程 → CALL → 查询。两条路径使用同一张空起始测试表；合法值行保留用于对照。

SQL 仅做了静态和客户端封装检查，**未在 Doris 上运行**。过程封装语法参考指定基线中的通用存储过程示例，未打开本问题修复或职责标签。准备者查阅过通用存储过程资料和通用测试语法，相关曝光说明在 `preparation-record.json`；不能宣称完全未看源码。

## 4. 怎样记录结果

观察到以下全部事实，才能提交 `reproduced_observation` 供审查：准确构建成立；前置建库/表/过程成功；正对照正常；直接 INSERT 返回溢出/严格模式错误且 id=2 不存在；CALL 返回成功且 id=1 不存在。原始客户端受影响行数也应记录，不以脚本退出码或 `ROW_COUNT()` 单独推断。

若 CALL 正常返回明确错误，记录为该环境下未复现“静默成功”，不能据此声称所有 4.0 已修复。权限、连接、建过程语法、超时等错误归 `setup_blocked` 或 `inconclusive`，不算未复现。没有拿到日志、源码对应关系或返回行数时列出缺项。

脚本采集完成不自动变成复现成功。由执行者填写 `return-status.json`，保留所有成功、失败和未复现输出。

## 5. 回传包与私有审查

回传：完整运行目录、填写后的两份 JSON，以及执行窗口内涉及节点的 FE/BE 日志片段。以 UTC 起止时间、query/load id（能取得时）、节点角色与版本关联日志；记录日志位置、抽取命令、截断/缺失情况。无权限取得日志也明确记录，不省略失败运行。

日志可能包含账户、内部地址等；原始件由执行者安全留存，交给有权访问的审查者。开发方可见副本如需脱敏，应标为派生件并附变更清单，不能称为原始输出。不要回传整个配置目录或凭据文件。

填完 JSON、补入日志后，在运行目录生成最终清单（`SHA256SUMS.initial` 只是脚本刚结束时的快照）：

```sh
python3 - <<'PY'
from pathlib import Path
import hashlib
root = Path('.')
files = sorted(p for p in root.rglob('*') if p.is_file() and p.name != 'SHA256SUMS.final')
Path('SHA256SUMS.final').write_text(''.join(
    hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.as_posix() + '\n' for p in files))
PY
```

先给 gaotianpeng 核验运行适用性。审查者不得根据已产出的两臂预测反向制定标签：先独立完成职责替代组、必要测试/golden、依据与反证，再锁定私有标签哈希。私有包存放在开发 checkout 外，不交给开发方；对外只返回适用性/隔离状态、证据缺项和私有包哈希。最终候选预测冻结后才做评分。

本包的新完整 SQL **不替换**已冻结预测所用的短 SQL。若审查确认该补充显著改变调查输入，须另版本化输入并在开发前同时重跑两臂；旧预测并列保留，不混比。

证据保留完毕后，由执行者决定是否运行 `cleanup-MANUAL-ONLY.sql`，只删除本次唯一测试库。脚本不自动执行清理。本包不涉及 #62968/#65741，不筛第三批，不改变不发布结论。
