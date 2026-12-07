# 12 · Coding Agent

> **主题定位**：让 Agent 在真实 Git 仓库里完成「理解 → 规划 → 改码 → 测试 → 修复 → 交付」的闭环。
> **当前状态**：**仅文档（4 章）**；`projects/coding-agent/` **尚未实现**，按 V2.1 阶段二推进。
> **依据**：[V2.1 优化方案](../audit/v2.1-plan.md) §3.4、§4.2、§5。

## 学习目标

学完本主题，你应能：

1. 说清 Coding Agent 与「聊天模型 + 复制粘贴」「IDE 补全」的本质区别。
2. 对比 Claude Code、Codex CLI、OpenHands、Aider 等代表产品的形态与取舍。
3. 设计仓库理解层：文件索引、符号搜索、依赖分析、上下文选择。
4. 设计「编辑 → 执行 → 测试 → 修复」闭环，并给出终止条件与安全边界。
5. 用 SWE-bench 类基准与自建 benchmark 评估 Coding Agent，识别评测陷阱。
6. 判断什么时候该复用成熟执行器（如 Claude Code CLI），而不是自己重写。

## 前置知识

- [11 · Harness Engineering](../11-harness-engineering/README.md)：执行循环、工具流水线、沙箱、恢复。
- [05 · 规划](../05-planning/README.md)：任务分解、计划校验、重规划。
- [03 · Tool Use](../03-tool-use/README.md)：工具定义与权限边界。
- 基本 Git 工作流（分支、diff、rebase）与测试框架（pytest/junit）。

## 章节地图

| 章 | 标题 | 核心问题 | 状态 |
|---|---|---|---|
| 01 | [Coding Agent 全景](01-coding-agent-overview.md) | 它是什么？与通用 Agent、补全工具有什么不同？ | ✅ |
| 02 | [仓库理解：索引、搜索与依赖](02-repo-understanding.md) | 怎么在几万文件里找到「该改的那几处」？ | ✅ |
| 03 | [编辑—测试—修复闭环](03-edit-test-repair-loop.md) | 怎么保证改对了、且没有改坏别的？ | ✅ |
| 04 | [基准评测与常见陷阱](04-benchmarks-and-pitfalls.md) | 怎么证明它真的行，而不是「demo 行」？ | ✅ |
| 05 | 执行器适配与 Workspace 隔离 | 复用 Claude Code 还是自研？ | ☐ 规划 |
| 06 | 多 Agent 编程的收益与成本 | 什么时候值得上多 Agent？ | ☐ 规划 |

> 质量优先于数量：未过的章节不写，避免「概念堆砌」。

## 与仓库已有资产的关系

| 资产 | 关系 |
|---|---|
| [11 Harness Engineering](../11-harness-engineering/README.md) | 提供执行循环、工具流水线、沙箱、checkpoint 的知识底座 |
| [harness-examples](../../code/07-frameworks/harness-examples/README.md) | 真实 DSH 插件实践，可对照「工具注册 + 权限」 |
| [teaching-agent/m05](../../projects/teaching-agent/m05_workflow.py) | 显式工作流 + HITL + Checkpoint 的工程样例 |
| [evals/](../../evals/README.md) | 评测数据与统一入口（自建 benchmark 的落点） |
| [V2.1 §4.2](../audit/v2.1-plan.md) | 项目目标与实施原则（复用执行器、隔离 Workspace、禁止自动合并） |

## 推荐学习路径

```text
01 全景（建立判断）
  → 02 仓库理解（解决「找得到」）
  → 03 编辑测试闭环（解决「改得对」）
  → 04 基准评测（解决「证明得了」）
  → 对照 11 Harness（理解运行时支撑）
  → 05/06（工程化与多 Agent，规划中）
```

## 本主题的「不做什么」

- 不自己重写 Claude Code：先复用成熟执行器，通过适配层接入（V2.1 §4.2）。
- 不做自动合并/部署：所有修改在独立 Workspace 与分支，交付 Diff 与报告，人工审批。
- 不用「模型自称测试通过」当结论：必须来自真实命令执行。
