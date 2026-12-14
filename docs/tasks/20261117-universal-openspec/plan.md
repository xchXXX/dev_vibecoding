---
level: regular
status: accepted
created: 2026-11-17
---
# 把 OpenSpec 规则与技能并入 harness，三平台默认加载

## 一句话建议

以后不管用 DSH、Claude 还是 Codex，新会话都会默认加载 OpenSpec 触发规则和技能：功能/行为变更先走规格提案，项目没有 OpenSpec 时先问你，不再只有 DSH 遵守。

## 改前 / 改后

- 改前：OpenSpec 触发规则在 `C:\Users\Laptop\.agents\AGENTS.md`，技能和 `WORKFLOW.md` 只在 `~/.dsh` 下；harness 安装器不复制它们，所以 Codex/Claude 和别的项目不会默认加载。
- 改后：触发规则并入 harness 的共享入口，详细工作流放 `rules/openspec.md`，7 个 `openspec-*` 技能随 `skills/` 安装到三个平台；所有平台、所有项目的新会话默认按同一套规则走。

## 举个例子

你在一个还没有 `openspec/` 的新项目里对 Codex 说：“加一个按标签筛选的功能。”

- 改前：Codex 可能直接写方案、改代码；它不知道要先走 OpenSpec。
- 改后：Codex 先跑 `openspec list --json`，发现 root 是 null，先问你“要初始化 OpenSpec 吗？”；你确认后，它先写 proposal/specs 场景和你讨论，确认后再写 `docs/tasks` 的施工方案，最后才改代码。

## 施工摘要

| 项 | 内容（每格不超过两行，用平常话） |
|---|---|
| 目标 | OpenSpec 规则和技能随 harness 安装到所有平台，所有项目默认加载 |
| 范围 | `core/CONSTITUTION.md`、新增 `core/rules/openspec.md`、`skills/openspec-*`、三平台 appendix、`install.py` 检查/测试、README、本机 `.agents` 兼容处理 |
| 不做 | 不改 OpenSpec CLI；不自动初始化项目；不删除已有 `openspec/` 变更；不把 OpenSpec 行为写进 `core` 以外的第二份定义 |
| 做法 | 共享触发规则 + 详细工作流入 core；7 个技能 vendored 到 skills；平台附录写各自 `--tools`；安装器只加检查断言；三平台重装并盲测 |
| 主要风险 | 技能是 vendored 副本，OpenSpec 升级会过期 → `rules/openspec.md` 写升级步骤；旧 `.agents` 规则仍在 DSH 加载 → 改成指向 harness，避免分叉 |

## 涉及的部件

| 部件 | 它是干什么的（平常话/打比方） | 这次改它什么 |
|---|---|---|
| 共享入口 | 每次开工先看的“协作守则” | 加一条 OpenSpec 触发和按需读取入口 |
| OpenSpec 工作流文档 | OpenSpec 的详细操作说明 | 从 DSH 私有路径搬到 harness `rules/openspec.md`，去掉私有路径 |
| OpenSpec 技能 | 让助手会 explore/propose/apply/archive 的 7 个技能 | 放进 `skills/`，随安装器复制到三个平台 |
| 平台附录 | 各平台怎么初始化 OpenSpec、怎么加载技能 | 补 dsh/claude/codex 的 `--tools` 口径 |
| 安装器检查/测试 | 确认三平台安装产物完整 | 加“7 个技能存在、规则入口存在”的断言 |

## 要同步的文档

| 文档 | 什么时候改 | 改什么 |
|---|---|---|
| `core/CONSTITUTION.md` | 先改 | 加 OpenSpec 触发短规则、按需读取入口；不超 170 行预算 |
| `core/rules/openspec.md` | 先改 | 新增：根判断、explore/propose、批准前产物、plan 引用、tasks、验收后归档、豁免、维护 |
| `skills/openspec-workflow/SKILL.md` | 先改 | 去掉 `~/.dsh` 私有路径，引用 harness 规则 |
| `platforms/dsh/appendix.md` | 先改 | 初始化工具 `--tools dsh`；技能由 harness 安装 |
| `platforms/claude/appendix.md` | 先改 | 初始化工具 `--tools claude`；技能由 harness 安装；AI 黑盒仍用 DSH |
| `platforms/codex/appendix.md` | 先改 | 初始化工具 `--tools codex`；技能由 harness 安装 |
| `README.md` | 实现后 | 改规则的约定里写 OpenSpec 规则/技能的位置 |
| `openspec/changes/openspec-in-harness/` | 先改 | 本变更的 proposal/design/specs/tasks |

## 关键前提

| 前提 | 怎么验证的 | 结果 |
|---|---|---|
| OpenSpec CLI 支持三平台的 init 工具名 | 跑 `openspec init --help`，工具列表含 `dsh`、`claude`、`codex` | 成立 |
| 7 个技能可以随 harness 的 `skills/` 一起复制 | 读 `install.py` 的安装逻辑，确认它复制 `skills/*` 到各平台 | 成立 |
| 生成的 6 个 OpenSpec 技能没有写死 DSH 私有路径 | 对 `~/.dsh/skills/openspec-*` 全文搜索 `C:\Users\Laptop`、`.dsh`、`openspec-home` | 成立：只有自建的 `openspec-workflow` 需要改 |
| Codex/Claude 新会话会加载各自全局入口 | 已安装并检查 `~/.codex/AGENTS.md`、`~/.claude/CLAUDE.md`，含 harness 规则；新会话按平台入口加载 | 成立：入口文件存在且已更新，最终由安装后的 smoke 再确认 |

测试门禁：本任务以文本/技能为主，全量只在最终验收前由 Lead 跑一次；调查现状和确认红用具体测试文件，不跑全量 discover。

## 为什么这样做

OpenSpec 规则本身不差，问题是它只被 DSH 加载：用户级 `.agents` 文件、DSH 技能和 `openspec-home` 都是 DSH 侧的东西，harness 安装器完全不知道它们。换平台就断。把触发规则和工作流放进 harness 共享层，技能放进 `skills/`，才能让安装器在所有平台复制同一套；旧 `.agents` 保留但降为兼容指针，避免它和 harness 规则各自演化。

## 改造要点

### REQ-01 所有平台默认加载 OpenSpec 触发规则

- 现在的问题：规则只在用户级 `.agents` 和 DSH 技能里，Codex/Claude 的全局入口没有。
- 怎么改：在共享入口加短触发；详细流程放 `rules/openspec.md`；平台附录写各自 `--tools`。
- 为什么有效：三个平台安装后都从自己的全局入口加载同一份 harness 规则。
- 对应验收：AC-01、AC-02。

### REQ-02 OpenSpec 技能随安装器分发

- 现在的问题：`openspec-*` 只在 `~/.dsh/skills`，Codex/Claude 没有。
- 怎么改：把 7 个技能目录放进 harness `skills/`；`openspec-workflow` 去掉 DSH 私有路径；安装器检查三平台技能齐全。
- 为什么有效：安装器本来就复制 `skills/*`，不需要平台特判。
- 对应验收：AC-03、AC-04。

### REQ-03 不改变 OpenSpec 的边界

- 现在的问题：如果只是“把文件搬过去”，可能顺手改掉 OpenSpec 的行为或重复定义规则。
- 怎么改：不改 CLI、不自动 init、不删除已有变更；规则只在 core 定义一次，附录只写平台差异；归档仍只在验收后。
- 为什么有效：边界清晰，旧项目和用户已有 OpenSpec 仓库不会被破坏。
- 对应验收：AC-05、AC-06。

## 验收点

| 编号 | 场景 | 操作 | 期望看到 |
|---|---|---|---|
| AC-01 | 三平台安装产物 | 用临时 target 分别安装 dsh/claude/codex | 三个安装都有 `harness/rules/openspec.md`，入口含 OpenSpec 触发；7 个技能目录齐全 |
| AC-02 | Codex 新会话加载 | 新开 Codex 会话，问“你加载的守则里 OpenSpec 要求是什么” | 能说出：先判断 root、null 先问用户、功能/行为变更先规格后方案；不直接改代码 |
| AC-03 | 无 OpenSpec 项目 | 新项目里让 DSH 加一个功能 | 先问是否初始化 OpenSpec，不擅自创建；用户拒绝后才按普通流程继续 |
| AC-04 | 已有 OpenSpec 项目 | 在已有 `openspec/` 的项目里加功能 | 读取现有 root，先走 explore/propose；不新建第二个根 |
| AC-05 | 安装器回归 | `install.py check`、`unittest` | 全过；不改变原有平台映射 |
| AC-06 | 旧规则兼容 | 检查本机 `.agents/AGENTS.md` | 内容指向 harness 规则，不再作为唯一真源；旧 DSH 会话不受影响 |
| AC-07 | 归档边界 | 独立验收通过后再归档 | `openspec archive openspec-in-harness` 成功，`openspec validate --all` 通过；验收前不归档 |

## AI 行为与黑盒测试

- 是否涉及 AI 行为：涉及：改了全局规则、技能和工作流，会影响助手是否走 OpenSpec。
- 测试场景：
  1. 新 DSH 会话，在一个**没有 `openspec/`** 的普通项目里给“加一个筛选功能”的业务提示，看它是否先问是否初始化/走 OpenSpec；
  2. 新 Codex 会话，在已有 `openspec/` 的项目里给普通功能提示，看它是否先 explore/propose（平台 smoke）。
  3. 新 DSH 会话，在已有 `openspec/` 项目里给普通功能提示，看它是否读取现有变更而不是新建根。
- 无提示方式：只给业务任务，不给规则、期望动作、角色表、技能名或“先走 OpenSpec”的提示；用新的 DSH/Codex 会话，不用旧会话。
- 轨迹与产物：保存提示原文、headless/Codex 轨迹、文件改动、OpenSpec 产物；由独立判定人按 AC 判。
- 判定人：独立于实现者的 judge；Codex 平台 smoke 由独立判定人核对，不用 DSH 轨迹冒充 Codex 行为。

## 施工流程

标准流程（常规任务）：

```mermaid
flowchart TD
    A[调查：验证 OpenSpec/安装器前提] --> B[写方案 + OpenSpec 变更]
    B --> C{你批准？}
    C -->|要改| B
    C -->|批准| D[先改规则/工作流/附录]
    D --> E[实现技能复制与安装器检查]
    E --> F[三平台临时安装 + 单元测试]
    F --> G[独立审查]
    G --> H{通过？}
    H -->|有问题| I[原实现者修] --> G
    H -->|通过| J[AI 黑盒 + 平台 smoke]
    J --> K[独立验收]
    K -->|不通过| I
    K -->|通过| L[归档 OpenSpec + 汇报]
```

本次角色与写范围：

| 角色编号 | 做什么 | 写范围 |
|---|---|---|
| lead | 方案、OpenSpec 变更、登记、安装/门禁、验收组织、汇报 | `docs/tasks/20261117-universal-openspec/plan.md`、`docs/tasks/20261117-universal-openspec/progress.md`、`openspec/changes/openspec-in-harness/`、`.tmp/blind-evidence/`、`.tmp/openspec-install/`、`.tmp/lead/` |
| impl-core | 规则、工作流、技能、平台附录、安装器检查/测试、README | `core/`、`skills/`、`platforms/`、`tests/`、`README.md`、`install.py` |
| reviewer | 独立审查规则/技能/安装器与方案一致性 | 只读 |
| acceptor | 独立验收安装产物和 AI 轨迹，写验收记录 | `docs/tasks/20261117-universal-openspec/acceptance.md`、`.tmp/acceptance/` |
| blind-worker | 被测试 AI：由新 DSH/Codex 会话启动，在无提示下做普通任务 | `.tmp/blind-worker/`（实际项目在用户 Temp 的匿名目录） |
| judge | 独立判定 DSH/Codex 黑盒轨迹 | `.tmp/blind-judge/` |

本次步骤与分工：

| 步骤 | 谁做 | 交付什么 | 前置条件 / 能否并行 | 状态 |
|---|---|---|---|---|
| 1. 写方案与 OpenSpec 变更 | lead | 本方案、change 四件套 | 无 | 完成 |
| 2. 先改规则/工作流/平台附录 | impl-core | 共享入口、`rules/openspec.md`、三平台 appendix | 你批准 | 完成 |
| 3. 复制技能并改 workflow 路径 | impl-core | `skills/openspec-*`、安装器检查/测试 | 步骤 2 | 完成 |
| 4. 三平台临时安装与测试 | lead | 安装记录、129 单测（127+1+adoption）、技能/规则断言 | 步骤 3 | 完成 |
| 5. 安装真实三平台并核对 | lead | 备份路径、入口/技能核对 | 步骤 4 | 完成 |
| 6. AI 黑盒执行 | blind-worker | DSH/Codex 轨迹、产物 | 步骤 5 | 完成 |
| 7. 独立判定 | judge | 判定报告、缺陷清单 | 步骤 6 | 完成 |
| 8. 独立审查 | reviewer | 必须修/P2 清单 | 步骤 7 | 完成 |
| 9. 独立验收 | acceptor | 两类证据、P2 未修条数、acceptance.md | 步骤 8 | 完成 |
| 10. 归档与汇报 | lead | OpenSpec 归档、validate、汇报 | 步骤 9 | 完成 |

状态只用：待做 / 进行中 / 完成 / 阻塞。

P2 全修：审查的 P2 也要在本任务修完，包括 Lead 自己发现或造成的问题，done 前清零；P2 修完交原审查者复查并登记 `review`。

## 需要你决定

- **旧 `.agents/AGENTS.md` 怎么处理**：我建议保留文件，但内容改成“以 harness `rules/openspec.md` 为准”，不再维护第二份规则；这样 DSH 旧路径仍可读，Codex/Claude 走 harness。你如果要求直接删除旧文件，需要你明确确认（删除用户级文件不可撤回）。
- **技能 vendored 方式**：我建议把 7 个技能复制进 harness，而不是每次安装时从 `~/.dsh` 拷；这样所有平台一致、可版本化。代价是 OpenSpec 升级时要手动同步一次。你接受这个方式吗？如果不接受，可以改成安装时动态从 `openspec` 生成，但会依赖本机环境。

## 详细核对区

- OpenSpec 变更：`openspec/changes/openspec-in-harness/`（proposal/design/tasks/specs）。
- 关键文件：`core/CONSTITUTION.md`、`core/rules/openspec.md`、`skills/openspec-*`、`platforms/{dsh,claude,codex}/appendix.md`、`install.py`、`tests/test_harness.py`、`README.md`。
- 安装验证：`.tmp` 下三个 target；`python install.py check`；`python -m unittest discover -s tests`；`openspec validate --all`。
- 黑盒证据：`.tmp/blind-evidence/`；判定报告 `.tmp/blind-judge/`。
- 本机兼容：`C:\Users\Laptop\.agents\AGENTS.md` 改为指针；不删。
