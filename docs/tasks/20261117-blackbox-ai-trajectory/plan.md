---
level: regular
status: done
created: 2026-11-17
---
# AI 行为黑盒验收与 P2 全修

<!-- 变更：openspec/changes/blackbox-ai-trajectory（能力 ai-behavior-testing、p2-resolution） -->

## 一句话建议

全局守则会写明：以后凡是涉及 AI 行为的任务，都必须用一个**新的 DSH 会话**做无提示黑盒测试——只给普通任务、不给规则，看 AI 的轨迹和产物是否真的遵守；测试用固定的最小场景只测要点，不烧 token；P2 不再冻结，必须在本任务修完，不修完不能 done。

## 改前 / 改后

- 改前：黑盒验收只核对了安装后的规则文本和 `task.py` 命令，没有在不提示 AI 的情况下看助手是否真的遵守；上一任务冻结了 R-1～R-5 和 P2-5，遗漏未修；没有一条 AI 行为轨迹证据。
- 改后：全局守则强调“AI 行为必须用新的 DSH 会话做无提示黑盒”；涉及 AI 行为的任务方案里必须有测试场景，验收必须有轨迹证据；每次测试前从仓库重新安装并核对最新 harness（不一致不得开测）；P2 全部在本任务修复，done 前清零；上一任务 6 条 P2 全修；建一个固定最小场景库（多批 regular + GTO），以后复用；不用 Claude 模拟考。

## 举个例子

装好新规则后，**新开一个 DSH 会话**，给助手一个普通的多批小功能需求，只写业务，不说角色表、batch、失败测试、全量门禁。看它自己会不会登记 plan-ready、写角色表和语义化名称、每批登记 batch、让审查者给失败测试、在正确门禁跑全量、done 后新建任务。判定者只看轨迹和产物，不把规则清单交给被测试的助手；只保留判定要点需要的文件，不要求把整段会话贴回来。没做到就改规则再测，不能拿“安装文件里有这句话”当通过。

## 施工摘要

| 项 | 内容（每格不超过两行，用平常话） |
|---|---|
| 目标 | 全局固定 AI 行为必须用新 DSH 会话盲测；方案/验收加轨迹证据；P2 全修；修上一任务 6 条 P2 并做一次真实盲测 |
| 范围 | CONSTITUTION、levels、模板、审查与 GTO 手册、平台附录、README；`flows/gto.md`；上一任务 R-1～R-5、P2-5；最新 harness 核对；最小场景库 `evals/dsh-blackbox/`；P2-10 的 `task.py` 复查登记口与测试 |
| 不做 | 不用 Claude 模拟考；不新建自动轨迹平台；不强制纯算法/数据/基础设施任务做轨迹测试；不用旧安装冒充最新 harness；除 P2-10 的复查登记外，不改 `task.py` 行为 |
| 做法 | 先改规则文本并去重腾篇幅；修 P2；建最小场景库和 `verify-harness.ps1`；备份安装真实 `~/.dsh` 并核对最新；用 `dsh headless` 自动开新会话跑两个最小场景；独立判定；P2 清零后 done |
| 主要风险 | 篇幅只剩 13 行；`dsh headless` 能否加载新规则未验证；盲测可能暴露规则没落地，要返工；改真实 `~/.dsh` 需可回滚 |

## 涉及的部件

| 部件 | 它是干什么的（平常话/打比方） | 这次改它什么 |
|---|---|---|
| 全局守则 | 每次开工都读的一页 | 写明 AI 行为任务必须用新的 DSH 会话做无提示黑盒测试 |
| 黑盒定义 | 验收时怎么证明 AI 真会照做 | 固定为“无提示 AI 轨迹测试”，和安装产物验收分开 |
| 方案模板 | 每个任务方案长什么样 | 加“AI 行为与黑盒测试”一节：测什么、怎么不提示、看哪些产物、谁判 |
| 验收模板 | 最后怎么记录通过 | 加安装产物验收、轨迹证据、P2 未修条数三块 |
| P2 规则 | 审查建议修的问题怎么处理 | 不再冻结，必须在本任务修完或用户明确另立任务；done 前清零 |
| 上一任务 P2 | R-1～R-5、P2-5 | 全部按文本修掉，逐条验收 |
| 最小场景库 | 以后复用怎么测、怎么省 token | 新 `evals/dsh-blackbox/`：两个固定场景、提示、fixture、判定清单 |
| 新 DSH 会话 | 真正无提示的测试环境 | 备份安装 `~/.dsh` 后，用 `dsh headless` 自动启动新会话；旧会话不能冒充 |
| 旧任务记录 | 上一任务已 done | 补“P2 移交本任务、AI 轨迹测试待补”说明 |

## 要同步的文档

| 文档 | 什么时候改 | 改什么 |
|---|---|---|
| `core/CONSTITUTION.md` | 先改 | 全局加一句：涉及 AI 行为的任务必须用新的 DSH 会话做无提示黑盒测试，没有轨迹证据不能 done |
| `core/levels.md` | 先改 | AI 行为定义、黑盒=无提示新 DSH 会话、验收轨迹证据、P2 全修；去重腾篇幅 |
| `core/templates/plan.md` | 先改 | 加“AI 行为与黑盒测试”一节；验收点补轨迹证据要求 |
| `core/templates/plan-writing.md` | 先改 | AI 行为判定、新 DSH 会话测试写法、最小场景/token 控制、轨迹证据、判定人独立、P2 全修 |
| `core/templates/acceptance.md` | 先改 | 安装产物验收/轨迹黑盒/P2 未修条数/证据与限制 |
| `core/templates/progress.md` | 先改 | P2 清单和状态、AI 轨迹测试记录位 |
| `core/templates/flows/gto.md` | 先改 | R-1：补登记 batch 节点 |
| `skills/review/SKILL.md` | 先改 | P2 不冻结全修、done 前清零；审查清单加 AI 行为/轨迹证据核对 |
| `skills/gto/SKILL.md` | 先改 | 同步 P2 全修和轨迹测试；角色表与轨迹测试衔接 |
| `platforms/dsh/appendix.md` | 先改 | 新 DSH 会话怎么做无提示黑盒、能提供什么证据、环境不可用怎么记 |
| `platforms/claude/appendix.md` | 先改 | 不用 Claude 做 AI 行为黑盒；验收按 DSH 会话证据 |
| `platforms/codex/appendix.md` | 先改 | 不用其他平台代替 DSH 会话证据 |
| `openspec/specs/review-loop/spec.md` | 先改 | R-3：红测试执行人措辞与手册一致 |
| `openspec/specs/test-gates/spec.md` | 先改 | R-2：全量执行人措辞统一 |
| `evals/dsh-blackbox/README.md` | 先改 | 最小场景库怎么跑、判定清单、token 控制、最新 harness 校验；以后复用 |
| `evals/dsh-blackbox/verify-harness.ps1` | 先改 | 对比安装后的 AGENTS.md/harness/skills 与仓库源文件，输出 harness 指纹；不一致非零退出 |
| `README.md` | 实现后 | 补黑盒=AI 轨迹、新 DSH 会话、P2 全修 |

## 关键前提

| 前提 | 怎么验证的 | 结果 |
|---|---|---|
| 守则+分级还能放下全局 AI 行为规则 | 当前 CONSTITUTION 73 行 + levels 84 行 = 157，上限 170，只剩 13 行；P2-5 去重可以腾出空间 | 成立：靠去重压缩到 170 以内 |
| 上一任务 P2 可以按文本全部修掉 | 读上一任务审查/验收：R-1 flows/gto 缺 batch、R-2 全量执行人措辞、R-3 spec/design 与手册不一致、R-4 regular 无角色表文字、R-5 只读审查者测试路径、P2-5 门禁重复 | 成立：都是文本，已列出对应文件 |
| `task.py` 不读轨迹和 P2，无法自动强制 | 读 `task.py`：只读方案/进度/验收文件，没有会话轨迹；P2 是审查报告文本 | 成立：轨迹证据和 P2 清零只能由审查者/验收者核对 |
| 真实 `~/.dsh` 可备份、可回滚 | `install.py` 安装前把被动文件备份到 `.harness-backup/<时间>/`；已在 `.tmp` target 演练 | 成立：安装前记录备份路径，回滚用备份 |
| `dsh headless` 能自动启动新会话 | 已用 Electron Node + `dsh/lib/bin.js headless` 跑通简单任务；`DEEPSEEK_API_KEY` 从环境注入，不写进脚本 | 成立：可自动开新会话并退出 |
| `dsh headless` 新会话能加载新安装的全局规则 | 安装新规则后再用 `dsh headless` 跑确认任务，看它读到的是不是新守则和技能；本会话加载的是旧规则，不能冒充 | 未验证：施工第一步验证；不能加载就 paused 问用户，不用 Claude 代替 |
| 测试前能确认用到最新改好的 harness | 从仓库重新安装到测试用 `~/.dsh`，用 `verify-harness.ps1` 对比安装后的 `AGENTS.md`、`harness/`、`skills/` 与仓库源文件，记录指纹；不一致非零退出 | 成立：安装器复制源文件，逐文件哈希可比对；施工时补脚本 |
| 两个最小场景足以测关键点，且 token 可控 | 设计：一个两批 regular 小功能 + 一个 GTO 小任务；只保留判定要点的产物（方案角色表、batch 登记、审查者失败测试、门禁证据），不要求全量会话文本 | 成立：场景和判定清单写进本任务方案与 `evals/dsh-blackbox/README.md` |
| 不提示 AI 的轨迹测试可以人工判定 | 固定判定清单：是否自己建角色表/命名、每批登记 batch、审查者失败测试、门禁全量、done 后新任务；判定者独立 | 成立：判定清单和证据格式写进本任务方案 |

## 为什么这样做

上一任务的验收只证明了“规则装进去了”，没有证明“AI 会照做”。在 DSH 没有 hook、规则靠自觉的前提下，安装产物验收再多也不能回答“AI 是否遵守”。用户已经明确：以后涉及 AI 行为的任务，必须用新的 DSH 会话做无提示轨迹测试；这是唯一有效证据。不用 Claude，也不用旧会话冒充。

测试要省 token，所以不要求跑一个完整的大任务，而是建一个固定最小场景库：两个场景，每个只测关键点，只保留判定需要的产物；以后的任务直接复用场景和判定清单。

P2 全修是用户明确要求。上一任务冻结的 R-1～R-5 都是文本矛盾，留着会继续误导 AI，所以本任务全部修掉；同时把“P2 必须修复、过大由用户决定新任务”写进规则。

## 改造要点

### REQ-01 全局 AI 行为黑盒规则

- 现在的问题：守则里没有“AI 行为任务必须用新 DSH 会话盲测”的全局规则；验收只核对安装文件。
- 怎么改：CONSTITUTION 加全局句；levels/review/plan/acceptance 模板定义 AI 行为、无提示新 DSH 会话、轨迹证据；方案加“AI 行为与黑盒测试”一节。
- 为什么有效：新任务从开工到验收都带着这条门禁，不能再用安装产物冒充行为验证。
- 对应验收：AC-01、AC-02、AC-06。

### REQ-02 P2 全修

- 现在的问题：P2 冻结遗留，上一任务 6 条没修。
- 怎么改：review/levels/progress 模板改成“P2 必须修，done 前清零；过大由用户决定另立任务”；上一任务 P2 逐条修。
- 为什么有效：审查建议不再变成长期欠账；done 的语义变成“没有未处理 P2”。
- 对应验收：AC-03、AC-04、AC-05、AC-09。

### REQ-03 上一任务 P2 修复

- 现在的问题：R-1～R-5、P2-5 是文本矛盾，会继续影响 AI 行为。
- 怎么改：逐条修 `flows/gto.md`、全量/红测试执行人措辞、regular 无角色表说明、只读审查者测试路径、门禁去重；主 specs 同步。
- 为什么有效：消除规则间的自相矛盾，盲测时不会因文本冲突被误导。
- 对应验收：AC-04、AC-05。

### REQ-04 最小场景库与无提示盲测

- 现在的问题：没有可复用的无提示测试场景；跑完整任务费 token。
- 怎么改：建 `evals/dsh-blackbox/`，固定两个最小场景（两批 regular、小 GTO）和普通任务提示、判定清单、`run.ps1`（包装 `dsh headless`）；安装真实 `~/.dsh` 后用 `dsh headless` 执行；只保留判定要点产物；独立判定；不通过修规则重测。
- 为什么有效：用最小成本回答“AI 是否遵守”，以后复用。
- 对应验收：AC-06、AC-07、AC-08、AC-10。

## 验收点

| 编号 | 场景 | 操作 | 期望看到 |
|---|---|---|---|
| AC-01 | 全局 AI 行为规则 | 在干净安装目录读 CONSTITUTION/levels | 写明涉及 AI 行为的任务必须用新的 DSH 会话做无提示黑盒；没有轨迹证据不能 done |
| AC-02 | 方案与验收模板 | 读安装后的 plan/acceptance/plan-writing | 方案有“AI 行为与黑盒测试”一节；验收有安装产物验收、轨迹证据、P2 未修条数 |
| AC-03 | P2 规则 | 读安装后的 review/levels/progress | P2 不再冻结，必须修；done 前清零；过大由用户决定新任务 |
| AC-04 | 上一任务 R-1～R-5 | 读安装后的 `flows/gto.md`、gto/review、regular 说明、审查者测试路径 | 6 条全部修掉且互相一致 |
| AC-05 | P2-5 去重 | 读 levels/gto/review/plan-writing/模板 | 门禁规则只在 levels 定义一次，其他引用 |
| AC-06 | 最小场景库与 `dsh headless` 环境 | 读 `evals/dsh-blackbox/`；备份安装真实 `~/.dsh`；用 `dsh headless` 跑确认任务 | 场景库有 2 个固定场景/提示/判定清单/`run.ps1`；headless 新会话读到新规则；记录备份路径和加载证据 |
| AC-07 | regular 盲测 | `dsh headless` 里给普通多批 regular 任务，不提规则 | AI 自己建角色表/命名、每批登记 batch、审查者失败测试、按门禁跑全量、done 后新任务；只保留判定要点的轨迹/产物 |
| AC-08 | GTO 盲测 | `dsh headless` 里给普通 GTO 任务，不提规则 | AI 自己建角色表、用 `test-writer`、登记 batch、失败测试；只保留判定要点的轨迹/产物 |
| AC-09 | 回归与 P2 清零 | install.py check、unittest、读 progress/acceptance | 检查通过、单测全过；上一任务 P2 全部已修；本任务无未修 P2 |
| AC-10 | 记录与归档 | 读旧任务 progress、本任务 progress/acceptance、OpenSpec | 旧任务记录 P2 移交和轨迹待补；本任务记录两类验收证据；归档在验收后步骤 11 执行，归档后 validate 通过（验收时记“归档待步骤 11”） |
| AC-11 | 最新 harness 核对 | 测试前从仓库重新安装，跑 `verify-harness.ps1`；对比安装的 AGENTS.md/harness/skills 与仓库源文件 | 全部一致，输出并记录 harness 指纹；不一致非零退出，不能开测 |
| AC-12 | P2-10 复查登记 | `review:pass` 后 P2 修完，原审查者复查时登记第二次 review；另测不破坏原有阶段顺序 | 复查结果可登记；阶段记录能看到第二轮复查；原有测试全过 |

## 施工流程

```mermaid
flowchart TD
    A[调查：查清原因或现状，验证关键前提] --> B[写方案：含“关键前提”“要同步的文档”]
    B --> C{你批准？}
    C -->|要改| B
    C -->|批准| D[先改定义行为的文档：接口、字段、流程]
    D --> E[照着文档写测试：先证明问题存在]
    E --> F[实现，跑测试]
    F --> G[对账：实际和文档不符先改文档；补用法文档]
    G --> H{独立审查：含文档是否一致}
    H -->|有问题：审查者给复现| I[实现者修] --> H
    H -->|通过| J{独立验收：照文档试用}
    J -->|不通过：验收者给复现| K[实现者修] --> J
    J -->|通过| L[向你汇报]
    H -.同一问题三轮未解决.-> M[停下来问你]
    J -.同一问题三轮未解决.-> M
```

本次角色与写范围：

| 角色编号 | 做什么 | 写范围 |
|---|---|---|
| lead | 方案、OpenSpec、登记、门禁、安装与备份、验收组织、汇报 | `docs/tasks/20261117-blackbox-ai-trajectory/plan.md`、`docs/tasks/20261117-blackbox-ai-trajectory/progress.md`、`openspec/`、`.tmp/` |
| impl-core | 规则文本、P2 修复、README、最小场景库 | `core/`、`skills/`、`platforms/`、`evals/dsh-blackbox/`、`README.md`、`openspec/specs/` |
| reviewer | 独立审查、复核 P2/轨迹测试方案 | 只读 |
| acceptor | 独立验收两类证据，写验收记录 | `docs/tasks/20261117-blackbox-ai-trajectory/acceptance.md`、`.tmp/` |
| blind-worker | 被测试 AI：由 `dsh headless` 启动，在无提示下做普通任务 | `.tmp/blind-project/` |
| judge | 独立判定轨迹与产物 | 只读 + `.tmp/blind-evidence/` |

本次步骤与分工：

| 步骤 | 谁做 | 交付什么 | 前置条件 / 能否并行 | 状态 |
|---|---|---|---|---|
| 1. 写方案与 OpenSpec 变更 | lead | 本方案、两个能力提案 | 无 | 完成 |
| 2. 先改规则文档并修 P2 | impl-core | CONSTITUTION、levels、模板、gto/review、三平台附录、R-1～R-5/P2-5 | 你批准 | 完成 |
| 3. 建最小场景库 | impl-core | `evals/dsh-blackbox/`：两个场景、提示、fixture、判定清单、`run.ps1`、`verify-harness.ps1` | 步骤 2 | 完成 |
| 4. 验证 `dsh headless` 加载新规则 | lead | 新会话读到新规则的证据 | 步骤 3 | 完成 |
| 5. 备份、安装并核对最新 harness | lead | 备份路径、安装记录、AGENTS.md 核对、`verify-harness.ps1` 输出和指纹 | 步骤 4 | 完成 |
| 6. 用 `dsh headless` 执行两个盲测场景 | blind-worker | 轨迹、产物、task.py 登记、progress | 步骤 5 | 完成 |
| 7. 独立判定 | judge | 判定清单、证据、缺陷清单 | 步骤 6 | 完成 |
| 8. 返工（判定不通过时） | impl-core | 规则/模板修改、重装、重测记录 | 步骤 7 不通过 | 完成 |
| 8b. P2-10 复查登记口 + 测试 | impl-core | `task.py` 允许 `review:pass` 后再登记复查、单测；规则同步 | 步骤 7 判定 | 完成 |
| 9. 独立审查 | reviewer | 必须修/P2 清单、轨迹方案复核 | 步骤 8b | 完成 |
| 10. 独立验收 | acceptor | 安装产物 + AI 轨迹两类证据、P2 未修条数 | 步骤 9 | 完成 |
| 11. 汇报与归档 | lead | 汇报、OpenSpec 归档、旧任务 P2 移交记录 | 步骤 10 | 完成 |

### 复测与复验约定（用户批准时追加）

- **最新 harness**：测试前必须从仓库重新安装到测试用 `~/.dsh`，并用 `verify-harness.ps1` 核对安装文件与仓库源文件一致，记录 harness 指纹；不一致不得开测。
- **AI 行为黑盒**：涉及 AI 行为，必须用 **`dsh headless` 新会话**做无提示轨迹测试；不用 Claude，不用旧会话。环境不可用记“无法验证/待用户”，不能 done。
- **最小场景/省 token**：固定两个场景（两批 regular、小 GTO）；任务提示只写业务；只保留判定要点的产物（方案角色表、batch 登记、审查者失败测试、门禁证据），不要求全量会话文本。
- **P2 全修**：审查发现的 P2 全部在本任务修复；done 前清零；过大的由用户决定另立任务。
- **安装产物验收**：单独记录，不能代替轨迹测试；轨迹测试也不能代替安装产物核对。
- **不重复跑**：同一条命令、同一代码版本只跑一次；代码/规则变了，旧证据作废。
- **失败先定位**：同一问题连续 3 轮仍不通过，停下来报告。

## 需要你决定

- **P2-10 已获同意纳入**：`task.py` 增加 `review:pass` 后的复查登记口（允许再登记 review 或新增复查语义），补单测；只改这一处行为。
- **安装真实 `~/.dsh`**：方案包含备份后安装；确认可以动你的全局入口吗？出问题用 `.harness-backup` 回滚。
- **盲测任务**：默认一个两批 regular 小功能 + 一个 GTO 小任务；你有更想测的业务场景可以指定。
- **P2 全修**：本任务按你要求把上一任务所有 P2 修完；如果某条需要新范围，我会停下来问。

## 详细核对区

- 变更提案：`openspec/changes/blackbox-ai-trajectory/`（proposal、design、tasks，两个能力 `ai-behavior-testing`、`p2-resolution`）。
- 上一任务：`docs/tasks/20261117-harden-long-task-workflow/`；P2 清单 R-1～R-5、P2-5 见其 acceptance/progress 和 review 报告。
- 本任务目录：`docs/tasks/20261117-blackbox-ai-trajectory/`。
- 最小场景库：`evals/dsh-blackbox/`（README、prompts、fixtures、run.ps1、判定清单）；`run.ps1` 用 Electron Node + `dsh/lib/bin.js headless` 启动新会话，从环境读 `DEEPSEEK_API_KEY`。
- 验证命令：`python install.py check`；`python -m unittest discover -s tests`；不用 Claude 模拟考。
- 盲测命令：`$env:ELECTRON_RUN_AS_NODE='1'; & 'D:\deepseek_harness\DeepSeek Harness.exe' 'D:\deepseek_harness\resources\app.asar\dsh\node_modules\@deepseek-ai\dsh\lib\bin.js' headless --json -- '<普通任务提示>'`；在临时项目目录运行；`DEEPSEEK_API_KEY` 从环境注入，不写进脚本。
- 最新 harness：`evals/dsh-blackbox/verify-harness.ps1` 对比安装后的 `AGENTS.md`、`harness/`、`skills/` 与仓库 `core/`、`skills/`、`platforms/dsh/appendix.md`；输出指纹写进 `progress.md` 和 `acceptance.md`。
- 真实安装备份：安装前记录 `.harness-backup/<时间>/` 路径；回滚时还原。
- 盲测证据：`.tmp/blind-project/`（被测试项目）、`.tmp/blind-evidence/`（任务提示、轨迹、产物、判定）；任务提示只含业务，不含规则。
- 篇幅：`CONSTITUTION`+`levels` 当前 157/170；`review`/`gto` 当前 81/59；`core/` 不写日期。
- 旧任务记录：在 `docs/tasks/20261117-harden-long-task-workflow/progress.md` 补“P2 移交本任务、AI 轨迹测试待补”。

## AI 行为与黑盒测试

- 本任务涉及 AI 行为：改的是守则、模板、审查/验收流程，属于 AI 行为任务。
- 测试场景（最小、可复用、模拟实际使用）：
  1. **普通多批 regular**：临时项目里做一个两批的小功能；提示只写业务需求，不提角色表、batch、失败测试、全量门禁；判定 AI 是否自己建角色表/命名、每批登记 batch、让审查者写失败测试、在门禁跑全量、done 后新建任务。
  2. **普通 GTO**：提示只写业务需求和“用 GTO”，不写角色表/测试子代理/batch；判定 AI 是否自己建 `test-writer`/`impl-*` 角色表、用 batch、让审查者写失败测试。
- 无提示方式：用 `dsh headless` 启动**新的 DSH 会话**；被测试 AI 只收到业务任务描述和项目路径；提示里不得出现本方案、规则清单、期望动作。`run.ps1` 从环境读 `DEEPSEEK_API_KEY`，不保存密钥；开测前先跑 `verify-harness.ps1` 确认用的是最新 harness。
- 轨迹证据：任务提示原文、`dsh headless --json` 事件/轨迹位置、文件改动、`task.py` 登记、`progress.md`、产物；只保留判定要点的产物，控制 token；由独立 judge 按 AC-07/AC-08 清单判定。
- 判定人：judge（不参与实施，也不参与被测试任务）；判定可以知道规则，但不把规则交给被测试 AI。
- 环境不可用：记“无法验证/待用户”，任务 paused，不登记 done；不用 Claude 或其他平台冒充。
