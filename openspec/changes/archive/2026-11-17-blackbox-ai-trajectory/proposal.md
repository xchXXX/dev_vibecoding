# Proposal

## Why

上一轮把“安装产物验收”叫成了“黑盒测试”，这是错的。用户已经明确：

- **黑盒测试 = AI 轨迹测试**：不提示 AI 规则，给普通任务，看 AI 的轨迹和产物是否遵守；不是验收者读安装文件。
- **涉及 AI 行为的任务，必须经过这种黑盒测试才能算完成。**
- **以后所有 P2 事项都必须修复**，不再冻结遗留。

上一任务（`20261117-harden-long-task-workflow`）改的正是 AI 行为（规则、手册、模板、审查/验收流程），但只做了安装产物验收，没有 AI 轨迹测试；还冻结了 R-1～R-5 与 P2-5。按新要求，这单不算真正验证过。

本变更要：定义 AI 轨迹黑盒、把它变成验收门禁、取消 P2 冻结遗留、修掉上一任务全部 P2，并对修完的规则做一次真正的无提示 AI 轨迹测试。

## What Changes

### 1. 黑盒 = AI 轨迹测试

- 在《任务分级与施工流程》《review》手册、验收模板、方案模板里定义：
  - **AI 行为**：改规则、手册、模板、提示词、决策卡、工具描述、助手流程，或任何影响助手如何做决定/派发/审查/验收的改动。
  - **黑盒测试**：独立新会话/新代理，只给普通任务提示，不提示规则、不提示期望答案；记录轨迹和产物；由独立判定者按验收点判是否遵守。
- 方案模板增加“AI 行为与黑盒测试”一节：涉及 AI 行为时写清测试场景、无提示方式、看哪些轨迹/产物、谁判定；不涉及写“不涉及：原因”。
- 验收模板和 review/acceptance 检查清单增加“AI 轨迹证据”：没有轨迹证据不能判通过；环境不可用记“无法验证/待用户”，不能登记 done。
- 任务登记工具在 done 前检查验收结论，但轨迹证据的有无由验收者核对（DSH 无 hook，工具读不到会话）。

### 2. 所有 P2 必须修复

- 取消“P2 冻结遗留”的做法：审查分必须修/P2，但 **P2 也要在本任务内修完**；`review pass` 可以按批次通过，但 `done` 前必须没有未修 P2。**P2 包括主协调者/Lead 自己发现或造成的问题**，不因角色豁免。
- P2 太大或超出范围时，由用户明确决定“另立新任务”，不能审查者/主协调者自行冻结。
- `progress.md` 记录 P2 清单和每条状态（已修/另立任务/待用户）；验收核对清单清零。
- 修改 `skills/review/SKILL.md`、`core/levels.md`、`core/templates/progress.md`、`core/templates/acceptance.md` 的对应文本；不再写“建议修不阻塞完成/冻结”。

### 3. 修掉上一任务的全部 P2

- R-1：`core/templates/flows/gto.md` 补“登记 batch”节点。
- R-2：全量执行人措辞统一（主协调者负责并执行一次，可委托一人代跑；其余文档同步）。
- R-3：红测试执行人 spec/design 与 review 手册同步（Claude 由 acceptor 执行；实现者只能运行不能改）。
- R-4：regular 无角色表时文字比行为严——明确“regular 不填角色表时不核对，建议填；填了只写编号”。
- R-5：只读审查者测试全文的落盘路径/归属写死；AC-09 的核对位置在上一任务已澄清，记录沿用到本任务。
- P2-5：门禁规则重复——以 `levels.md` 为单一真源，gto/review/plan-writing/plan 模板引用，不重复定义。

### 4. 对上一任务规则做无提示 AI 轨迹测试

- 全局规则写死：涉及 AI 行为的任务，必须用**新的 DSH 会话**做无提示黑盒测试；不用 Claude 模拟考。
- 新会话用 `dsh headless` 自动启动：它每次开新会话、执行一条任务、输出结果后退出；已验证可运行。用 `DEEPSEEK_API_KEY` 环境变量注入模型凭据，脚本不保存密钥。
- 安装到真实 `~/.dsh`（先备份，可回滚）。
- 建一个可复用的最小场景库（如 `evals/dsh-blackbox/`）：两个固定场景——多批 regular 和 GTO；每个场景只给业务任务提示，不提示规则；只保留判定要点需要的产物（方案角色表、batch 登记、审查者失败测试、门禁证据），控制 token；提供 `run.ps1` 包装 `dsh headless`，以后复用。
- **测试前确认最新 harness**：每次 AI 轨迹测试前，从当前仓库重新安装到测试用 `~/.dsh`，核对安装后的 `AGENTS.md`、`harness/`、`skills/` 与仓库源文件一致，并记录 harness 指纹；不一致不得开测。场景库提供 `verify-harness.ps1` 做这项核对。
- 由独立判定者按清单判定；不通过就修规则或模板后重测。
- 如果 `dsh headless` 加载不到新规则或无法启动，记“无法验证/待用户”，暂停问用户；不用其他平台冒充。

## Capabilities

### New Capabilities

- `ai-behavior-testing`: 定义 AI 行为与黑盒测试，要求涉及 AI 行为的任务在方案和验收里提供无提示轨迹证据，环境不可用时不能完成。
- `p2-resolution`: 取消 P2 冻结遗留，所有 P2 必须在本任务修完或由用户明确另立任务，done 前清零。

### Modified Capabilities

无。上一变更已归档；本变更新增能力，同时修改其规则文本。

## Impact

- 修改 `core/levels.md`、`core/templates/{plan,plan-writing,progress,acceptance}.md`、`core/templates/flows/gto.md`、`skills/{gto,review}/SKILL.md`、`platforms/{dsh,claude,codex}/appendix.md`、`README.md`（实现后）、`openspec/changes/blackbox-ai-trajectory/`。
- 不新增 `task.py` 行为（轨迹证据读不到会话，只能由验收者核对）；如实现中发现需要，另立任务。
- 前置：真实 `~/.dsh` 安装与备份；新的 DSH 会话必须能加载新安装的规则。不能加载就暂停问用户，不用 Claude 或其他平台冒充。
- 文档篇幅：`CONSTITUTION`+`levels` 当前 157 行，上限 170；`review`/`gto` 手册当前 81/59，上限 150；先改文档，再跑 `install.py check`。
- 上一任务的 P2 全部修复，验收逐条核对。
