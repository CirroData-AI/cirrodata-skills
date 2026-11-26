# 模块架构

从工单到本地提交，CLI 在操作者的工作区内记录输入、产物和授权。下图标出每一阶段读取的数据和可以写入的位置。新工单从[快速开始](../README.md#快速开始)进入。

```mermaid
flowchart TB
    entry["使用入口<br/>Codex / Hermes / Claude Code + Agent Skills"]
    cli["CLI · cirrodata_skills/<br/>问题草稿与绑定 · 任务列表与恢复 · 环境诊断"]
    control["工作流控制面 · Makefile + scripts/<br/>阶段编排 · 状态解析 · 阻断与下一步"]
    entry --> cli --> control

    subgraph repair["受约束的修复链路"]
        direction LR
        locate["定位与范围<br/>Patch Plan · 仓库索引<br/>Context Pack · Spec · Manifest"]
        candidate["Candidate<br/>候选补丁 + Quality Gate<br/>不修改 Doris 工作树"]
        executor["Patch Executor<br/>独立人工审批<br/>仅应用 Manifest 允许的文件"]
        verify["运行验证<br/>环境预检 · 精确回归<br/>同一测试 fail-before / pass-after"]
        delivery["本地交付<br/>issue_verified 后规划提交<br/>独立人工提交审批"]
        locate --> candidate --> executor --> verify --> delivery
    end

    control --> locate
    rules["声明式知识 · knowledge-map/<br/>语义规则 · 分支映射 · 测试策略"] -. "定位与测试依据" .-> locate
    contracts["契约校验 · schemas/ + artifact metadata<br/>RUN_ID · 准确基线 · 父产物哈希 · 严格 profiles"] -. "各阶段校验" .-> control
    workspace[("调用方自有 workspace<br/>冻结输入 · 索引 · 当前 run 产物<br/>审批收据 · 日志与证据包")]
    control -. "读写运行状态；安装目录只读" .-> workspace
    doris[("独立 Doris 工作树与运行环境<br/>源码 / 测试 / FE / BE")]
    doris -. "只读源码与测试证据" .-> locate
    executor -->|获批后应用补丁| doris
    doris -. "部署来源与测试观察" .-> verify
    delivery -->|获批后本地提交| doris
    replay["分支资格与回放 · cirrodata_skills/<br/>基线检查 · 场景准备 · 恢复 · 资格汇总"] -. "复用既有阶段与门禁" .-> control
    evaluation["离线评估与工程门禁 · evaluation/ + tests/<br/>冻结预测 · 隔离标签 · cohort / 非回退检查"] -. "独立评估，不向 Candidate 提供标签" .-> control

    classDef gate fill:#fff4db,stroke:#b7791f,color:#553c10
    classDef storage fill:#edf6ff,stroke:#4676a9,color:#183b56
    classDef support fill:#f3f4f6,stroke:#7b8492,color:#293241
    class executor,delivery gate
    class workspace,doris storage
    class rules,contracts,replay,evaluation support
```

实线表示阶段推进和获批后的写入。虚线表示数据来源和校验关系。Manifest 规定可编辑范围。Context Pack 和仓库索引用于提供定位线索。

分支资格按基线、领域和平台记录。产品发版另走 `release-package`、`release-readiness` 和双角色审批。[兼容矩阵](compatibility-matrix.md) · [版本说明目录](releases/README.md)
