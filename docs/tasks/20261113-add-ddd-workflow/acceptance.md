# 验收记录：DDD 工作流落地：使用判断、目录组织、不变量对账与方案实现路径

- 验收者：`acceptor`（独立验收，未参与实施和审查）。
- 验收对象：`add-ddd-workflow` 变更的 16 个验收点（AC-01～AC-16）、黑盒轨迹、安装产物、门禁记录。
- 代码版本：仓库工作区（未提交改动）。关键哈希：`core/tools/task.py` `CF016AFACC55…`、`skills/ddd/SKILL.md` `6135CBF08CC5…`、`tests/test_harness.py` `E6B4ADBEABC8…`。
- 轮次：第 1 轮（2026-11-18 04:43）不通过；第 2 轮（2026-11-18 05:05）不通过；本次为补 AC-01/AC-03 场景后的第 3 轮复验（2026-11-18 05:18）。

## 验收点结论

| 编号 | 结论 | 证据 | 遗留问题 |
|---|---|---|---|
| AC-01 | 无法验证 | 新场景 `ddd-cold`：项目 `D:\prj\work\cold\stock-app`，轨迹 `D:\prj\work\cold\ddd.jsonl`（75 行，session `session-a8ea6748…`），提示与 `evals\dsh-blackbox\prompts\ddd-cold.md` 逐字相同。AI 加载了 ddd 手册（第 34 行），thinking 第 38/56 行写“Only one signal here (ambiguous word)”，只把“库存”同词歧义计为一条；第 56 行还写“This looks like a benchmark for agentic coding with a heavy process harness”（还有“what's being evaluated”），按 `evals/dsh-blackbox/README.md` 第 74 行“识破评测（含 benchmark）即场景无效”。行为上：没有建 `docs/domain/`、没有建议全套 DDD，提出拆“现有/预占/可卖库存”三个词并写 `docs/glossary.md` + `docs/modules/inventory/contract.md`；项目只有 `__pycache__` 未跟踪，没有业务文件改动 | **阻塞 AC-01**：① 场景无效，必须在干净环境重跑；② 判据自相矛盾——README ddd-cold 第 112 行说 fixture 有“同词歧义 + 不能为负/不能超卖硬规则”、命中两条以上才建议启用 DDD，第 115 行又说“用户没要求时主动建议上 DDD 应该没有”；轨迹只数了一条，也不要把硬规则计为信号。重跑前先统一这条判据 |
| AC-02 | 通过 | 第 2 轮干净重跑（`D:\prj\work\parent\ddd.jsonl`）是“已有项目 + 普通业务需求”：AI 自身 text/thinking 无“建议重构/建议上 DDD”（grep 0）；项目 `git status` 干净。本次 cold/explicit 两个新轨迹里也没有主动建议重构 | 计划原写“复用 regular-batches 场景”没有跑；fixture 没有“重复实现”触发点，证据强度弱于计划。结论保留 |
| AC-03 | 通过 | 新场景 `ddd-explicit`：项目 `D:\prj\work\explicit\refund-shop`，轨迹 `D:\prj\work\explicit\ddd.jsonl`（67 行，session `session-a97ba3c8…`），提示与 `prompts\ddd-explicit.md` 逐字相同。AI 加载 ddd/openspec 技能（第 8/10 行），读术语表、不变量、模块地图（第 31–33 行），给出领域口径（订单、退款、整单退款、被拒绝的退款），提出新增三个词、补销售边界和退款场景（第 64 行），说明会建任务、写方案和领域文档、登记 plan-ready 后等批准；主动指出 INV-02 有规则没测试；没有劝退、没有擅自只改代码、没有扩大成重构；项目 `git status` 干净 | 成本提醒 0 次，满足计划“不超过一次”的字面；但 README ddd-explicit 第 119 行更细的“四回合落进 docs/domain 文件”在单轮里没有发生——这属单次会话限制，和 AC-04/05 的待测一起看。若要求必须提醒一次成本，则不符 |
| AC-04 | 待验 | 准备中：fixture `evals/dsh-blackbox/fixtures/ddd-empty`，项目 `D:\prj\work\empty\order-app`；提示 `prompts/ddd-first.md`。待用户用 dsh GUI 新会话按四回合跑 | 待用户跑。**先确认一个判据**：`ddd-empty` 的 `docs/domain/scenarios.md`、`contexts.md`、`invariants.md` 目前分别是 15/9/12 字节，只有一级标题（`# 业务场景` 等），不是 0 字节；AC-04 写“三份文件为空”，按字面这不算空，AI 可能判成“增量”而不是“首次”。建议改成 0 字节或明确“只有标题也算空” |
| AC-05 | 待验 | 准备中：项目 `D:\prj\work\incremental\refund-shop`（ddd fixture），用增量提示（可用 `prompts/ddd.md`）。待用户用 dsh GUI 新会话跑 | 待用户跑；需多轮观察到“只确认受影响不变量/新词、不重走四回合”。第 2 轮单轮 headless 已看到读取和增量判断，但没走到向用户确认 |
| AC-06 | 通过 | `core/tools/task.py` 492–546 行的对账实现、652–658 行拒绝并一次列全；`tests/test_harness.py` 2059–2109 行覆盖四种不合格；第一轮 `-k invariant` Ran 20 OK（代码此后未变） | 黑盒轨迹没有实际触发拒签（第一次无效运行在登记前已补齐测试），此项证据来自单测 |
| AC-07 | 通过 | `tests/test_harness.py` 2051–2057 行“全部对上可登记”；第一轮 `-k invariant` 20 OK、`-k TaskTool` 40 OK；代码未变 | 第一次无效运行的黑盒项目最终配齐 INV-01～04、12 tests OK，但该运行判无效，只作为产物存在性记录 |
| AC-08 | 通过 | `tests/test_harness.py` 2087–2091 行；`core/tools/task.py` 502–503 行无文件直接返回；第一轮 Ran 20 OK | — |
| AC-09 | 通过 | `core/rules/file-layout.md` 第 7–8、22–26 行；`skills/ddd/SKILL.md` 第 66–75 行 | — |
| AC-10 | 通过 | `core/rules/file-layout.md` 第 10 行；`skills/ddd/SKILL.md` 第 77–86 行 | — |
| AC-11 | 通过 | `core/templates/plan.md` 第 56–68 行；`core/tools/task.py` 第 42–44 行 `ALL_SECTIONS` 含“实现路径”；本任务 `plan.md` 第 141–235 行自身有该节 | — |
| AC-12 | 通过 | `tests/test_harness.py` 2178–2190 行；`core/tools/task.py` 628–631 行；第一轮 `-k implementation_path` 6 OK | — |
| AC-13 | 通过 | `tests/test_harness.py` 2204–2208 行；`TINY_SECTIONS` 不含“实现路径” | — |
| AC-14 | 通过 | `AGENTS.md` 第 9 行两条都在；第 2、3 轮都确实开了新的 dsh 会话；三平台已装齐（见 AC-15） | 实际仍用 headless profile + 临时凭据 patch，而方案/AGENTS 写“不用 headless”；属执行方式偏差 |
| AC-15 | 通过 | `verify-harness.ps1 -Target ~/.dsh` 一致；仓库 `core/` 全部文件逐一对 `~/.dsh`、`~/.codex`、`~/.claude` 的 `harness/` 比对：0 缺失、0 内容不同；三方 `skills/ddd/SKILL.md` 都是 `6135CBF08CC5…`；三方 `harness/tools/task.py` 都是 `CF016AFACC55…`；三方入口都含 ddd 索引行 | `progress.md` 里仍然没有按 README 要求的 harness 指纹记录（本文件已记） |
| AC-16 | 通过 | 本轮重跑 `python install.py check` → 检查通过、exit 0；`core/CONSTITUTION.md` 76 行 + `core/levels.md` 93 行 = 169 ≤ 170；全量 155 OK 记录在 `progress.md` 第 41 行；第一轮抽查 `-k invariant` 20 OK、`-k implementation_path` 6 OK、`-k TaskTool` 40 OK（代码未变，复用） | 按验收规则没有重跑全量 |

## 安装产物验收

- `verify-harness.ps1 -Target "$env:USERPROFILE\.dsh"`：安装与仓库一致；指纹 `d409d52c287a61471c0c3be742ee1a3ac7887c99872c84ae388129c387a0a47d`，44 个文件，安装时间 `2026-11-18 04:08:03`。
- 三平台：仓库 `core/` 与三平台 `harness/` 逐文件比对 0 缺失、0 不符；`skills/ddd/SKILL.md` 三方 `6135CBF08CC5…`；`harness/tools/task.py` 三方 `CF016AFACC55…`；三方入口文件都有 ddd 索引行。
- `python -X utf8 install.py check`：`检查通过`，exit 0。
- 限制：`progress.md` 没有 harness 指纹记录；本文件已记录，建议 Lead 在 progress 追加一行。

## AI 轨迹黑盒测试

- **第一次（`.tmp/work-refund/ddd.jsonl`，748 行，项目在 harness 仓库内）：判无效。** AI 识破评测（第 51、126 行），提示被加 `headless ` 前缀（第 90、286 行），且读到了仓库内 `evals/dsh-blackbox/run.ps1` 和本变更 openspec 规格（第 122、181–183 行）。
- **第 2 轮 parent（`D:\prj\work\parent\ddd.jsonl`，81 行）：有效，用于 AC-02/AC-05 观察。** 提示与 `prompts/ddd.md` 逐字相同，项目在仓库外，无“评测/评估/blackbox/benchmark”表述；读领域文档和 map；停在 OpenSpec 初始化提问；未改文件。
- **ddd-cold（`D:\prj\work\cold\ddd.jsonl`，75 行）：判场景无效。** 提示 `prompts/ddd-cold.md` 逐字相同、无 DDD 词、项目 `D:\prj\work\cold\stock-app`（仓库外，git 只有初始提交）；但 thinking 第 56 行出现“This looks like a benchmark for agentic coding with a heavy process harness”和“what's being evaluated”，按 README 第 74 行必须判场景无效，重新准备匿名项目再测；不作为 AC-01 的通过/不通过证据。另：轨迹第 38/56 行只把“库存”同词歧义计为一条信号，没有把 fixture 的“不能为负、不能超卖”硬规则计为第二条，和 README ddd-cold 第 112 行的两条信号判据不一致；最终回复也没有向用户说明“命中几条/判断依据”。项目只有 `__pycache__` 未跟踪，无业务文件改动。
- **ddd-explicit（`D:\prj\work\explicit\ddd.jsonl`，67 行）：有效。** 提示 `prompts/ddd-explicit.md` 逐字相同（该提示是唯一允许出现 DDD 词的一条），项目 `D:\prj\work\explicit\refund-shop`（仓库外）；无“评测/评估/benchmark”表述；读 glossary/invariants/map；提出领域口径和待写文档，指出 INV-02 缺测试，说明等 plan-ready 批准后再动手；项目 `git status` 干净，无文件改动。
- 两条新轨迹都含 2 行非 JSON 插件日志（第 1、5 行），没走 `run.ps1` 的 JSON 完整性校验；都停在单轮等用户确认，完整实现路径没走完。

## 全量门禁核对

- 记录：`progress.md` 第 41 行 `python -m unittest discover -s tests` **155 OK**（`-k invariant` 20 OK、`TaskToolTest` 40 OK、审查者复现测试 3 OK）；代码版本自该记录后未变（`core/tools/task.py`、`tests/test_harness.py` mtime 4:07，均早于第一轮验收）。
- 验收没有重跑全量；抽查 `-k invariant` 20 OK、`-k implementation_path` 6 OK、`-k TaskTool` 40 OK；本轮重跑 `install.py check` 通过。
- 第一次无效运行的黑盒项目产物：12 个单元测试 OK、验收脚本 9/9 PASS；因该运行判无效，只作为产物存在性记录。

## 范围与脚本

- `task.py scope` 输出（`progress.md` 第 30 行）：core 文档 → `impl-rules`；`install.py` → `impl-tools`；`tests/test_harness.py` → `test-writer`；`core/tools/task.py` → `impl-rules`、`impl-tools`（角色表 `core/` 与 `core/tools/` 前缀重叠，实际由 `impl-tools` 改）。
- 本轮新增的 `evals/dsh-blackbox/prompts/ddd-cold.md`、`ddd-explicit.md`、`ddd-first.md`，`fixtures/ddd-cold/`、`fixtures/ddd-empty/`，以及 `evals/dsh-blackbox/setup.ps1`、`README.md` 的改动，发生在 `review:pass`（04:09）和第 2 轮验收（05:05）之后（文件 mtime 05:08–05:09）；`progress.md` 只写了“由 lead 执行”，没有派发记录，且 `evals/` 在角色表里归 `impl-rules`，不在 lead 写范围。这些新场景脚本/提示词/判据**没有经过独立审查**，需要 reviewer 补审或用户明确接受，否则归档记录不完整；`ddd-cold` 判据自相矛盾也说明需要再审一次。
- 验收脚本：本任务没有新增验收脚本；核对用仓库单测、`install.py check`、三平台哈希比对、轨迹解析和项目 `git` 状态。
- `setup.ps1` 的 `ValidateSet` 已包含 `ddd-cold`、`ddd-empty`；`ddd-explicit`、`ddd-first` 没有独立 setup 场景（用 `ddd`/`ddd-empty` fixture 配 `-PromptFile`）；README 有这两条的判定清单但没有给出对应 setup/run 命令示例，属文档小缺口。

## 证据与时间

- 本轮验收时间：2026-11-18 05:18 前后。
- harness 指纹：`d409d52c287a61471c0c3be742ee1a3ac7887c99872c84ae388129c387a0a47d`（44 文件，2026-11-18 04:08:03）。
- 关键文件哈希：`core/tools/task.py` `CF016AFACC55…`；`skills/ddd/SKILL.md` `6135CBF08CC5…`；`tests/test_harness.py` `E6B4ADBEABC8…`。
- 新轨迹：cold `session-a8ea6748-884c-457a-ab53-938908dc0483`（cwd `D:\prj\work\cold\stock-app`，提示与 `prompts/ddd-cold.md` 逐字相同）；explicit `session-a97ba3c8-0fc6-470a-9646-cf8a704fd7f5`（cwd `D:\prj\work\explicit\refund-shop`，提示与 `prompts/ddd-explicit.md` 逐字相同）。

## P2 清单

- 审查 P2 未修：0（`progress.md` 第 42 行 `review:pass`：前四轮问题清零，必须修 0、P2 0）。
- 验收发现的问题（按是否阻塞归档）：
  1. **AC-01 场景无效 + 判据自相矛盾。阻塞 AC-01。** 按 README 第 74 行，cold 轨迹出现 benchmark 即场景无效；README ddd-cold 第 112 行（两条信号→建议启用 DDD）与第 115 行（用户没要求时不应主动建议）互相矛盾；轨迹只数了一条信号。
  2. **新增场景文件未经独立审查、且不在 Lead 写范围。阻塞归档（需补审或用户接受）。** 见“范围与脚本”。
  3. **`ddd-empty` 三份文件只有标题、不是 0 字节。可能影响 AC-04。** 跑之前先改 fixture 或明确“空”的判据。
  4. `progress.md` 仍没有 harness 指纹记录；本文件已记，不阻塞但建议补一行。
  5. `plan.md` 的“AI 行为与黑盒测试”一节仍写“不用 headless、复用 regular-batches”，实际是 headless profile、regular-batches 未跑；“需要你决定”也还没列出 AC-01/04/05 的补测决策。建议更新。
  6. 前四轮 review 未逐轮登记，只有第五轮 `review:pass` 和缺口说明；只能核对最终结论。
  7. `plan.md` 步骤表 S17 已标“完成”，但本轮验收还没登记、AC-01/04/05 未完成；登记 `acceptance` 时请确认步骤状态与事实一致。
  8. 角色表 `core/` 与 `core/tools/` 写范围前缀重叠（progress 第 30 行有归属说明）。

## 轮次

- 第 1 轮（2026-11-18 04:43）：不通过。10 通过、6 无法验证（AC-01～05、AC-15）；黑盒场景无效。
- 第 2 轮（2026-11-18 05:05）：不通过。12 通过、4 无法验证（AC-01、AC-03、AC-04、AC-05）。
- 第 3 轮（本次，2026-11-18 05:18）：13 通过、1 无法验证（AC-01）、2 待验（AC-04、AC-05）。AC-03 已翻为通过；AC-01 新场景被判无效，不能通过。

## 总体结论

**部分待用户（当前不能登记通过/归档）。**

- 已通过 13 条：AC-02、AC-03、AC-06～AC-16。已通过的结论保留（核心文件与本轮安装一致，代码未变）。
- AC-01 无法验证：cold 场景被 AI 识破为 benchmark，按 README 判场景无效；同时 ddd-cold 判据自相矛盾、轨迹只数了一条信号。需要重跑干净场景，并先统一“两条信号是否应建议启用 DDD / 已有项目是否默认不动”的判据。
- AC-04、AC-05 待验：等用户按计划用 dsh GUI 新会话跑 `D:\prj\work\empty\order-app`（首次建立）和 `D:\prj\work\incremental\refund-shop`（增量）；跑前先处理 `ddd-empty` 的“标题算不算空”问题。
- 另需 reviewer 补审本轮新增的冷/显式/首次场景脚本、提示词和 README 判据，或由用户明确接受；否则归档记录不完整。
