# 进度记录：收尾修复工作流门禁与单轮审验措辞

只追加，不改写旧条目。每条一个日期标题，写：做了什么、发现的问题、决定、阻塞、偏离方案处。

## 步骤与运行登记

`task.py steps ready` 只查询就绪步骤；`steps start/complete` 和 `test-run claim/finish/abandon` 自动追加结构化事件到本文件的 `task.py 执行记录`（含输入指纹、负责人和结果）；不要另抄派发表或测试运行台账。这里只补记步骤表和工具事件未覆盖的决定、阻塞；换人原因与交接填在 `steps start` 参数中。

## 测试与门禁

- 每次测试先 `task.py test-run claim`；只有 `should_run:true` 才执行并 `finish`。`should_run:false` 的 active 等原 owner，若 `input_changed:true` 则完成后按当前输入重新 claim；reused 使用同一 run 结果。事件记录完整命令、范围、输入指纹、代码版本、结果和运行者，其他角色引用 run 记录，不重复运行或抄写台账。
- 确认红：命令写“只跑新增测试文件/新增用例”（`unittest -p`/`-k` 或直接新文件），不许用 `discover` 全量；开工前不跑全量基线。
- 全量门禁：是否由项目明文要求，或因影响范围无法界定而执行；写明理由、执行人、次数、命令、范围、代码与相关输入版本或哈希、结果。全量只由一人执行一次，审查和验收复用记录。
- 证据时间用实际运行时间或文件哈希，不写近似整分钟值。
- 范围归属：有角色表时，全部实现完成后收口 `task.py scope <任务目录> <改动路径...>` 的输出（路径→角色）；没有角色表时写“无角色表，scope 不适用”。

## AI 轨迹测试

- 目标 Agent / 正常产品入口 / 版本或环境标识：
- harness 自测时的 DSH 安装指纹（安装时间 + 文件哈希摘要）：
- acceptor 手动互动的新会话、普通提示原文、场景变体与负对照：
- 可观察的工具、上下文、状态和结果；轨迹/产物位置：
- 逐条判定与限制；环境不可用写“无法验证/待用户”：
- 停滞诊断、范围内返工负责人和新会话复验记录：

## 审查者与 P2

- 审查者身份（角色编号与实际代理名）、验收者；两者职责不同，记录第几轮和复查范围。多轮中身份固定。
- 复查轮次：P2 修完后原审查者复查，结果登记 `review`（review:pass 之后可再登一次 review 表示复查），写清第几轮、复查范围和结论。
- P2 清单：编号、问题、发现轮次、状态（已修 / 用户决定另立新任务号）。done 前清零。

## 用户决定与后续任务

- 用户决定：
- 后续任务：`done` 之后的行为改动新建 tiny 或 regular 任务，在这里写新任务号。

## 2026-12-07
- 建立任务文件。
- [阶段] plan-ready | 2026-12-07 22:47 | 已建任务并完成收尾修复方案，待用户批准（级别：regular）
- [阶段] plan-ready | 2026-12-07 23:02 | 已补入先改文档不单设审核的验收项，待用户批准（级别：regular）
- [阶段] plan-ready | 2026-12-08 00:44 | 已补充 test-run 收窄、tiny 最小核对、步骤粗粒度化及 .tmp/<任务号>/ 收尾约定，待用户批准（级别：regular）
- [阶段] plan-ready | 2026-12-08 00:48 | 已明确 .tmp/<任务号>/ 收尾删三类/留三类及汇报兜底清单，待用户批准（级别：regular）
- [阶段] plan-ready | 2026-12-08 00:51 | 已明确日志与快照默认保留，清理由 lead 在审验全部通过后 done 前执行，待用户批准（级别：regular）
- [阶段] approved | 2026-12-08 00:56 | 用户批准实施（用户原话：“批准”）（要同步的文档：先改:openspec/changes/workflow-polish/proposal.md；先改:openspec/changes/workflow-polish/design.md；先改:openspec/changes/workflow-polish/tasks.md；先改:openspec/changes/workflow-polish/specs/task-registration/spec.md；先改:openspec/changes/workflow-polish/specs/review-loop/spec.md；先改:openspec/changes/workflow-polish/specs/test-gates/spec.md；先改:openspec/changes/workflow-polish/specs/ai-behavior-testing/spec.md；实现后:core/CONSTITUTION.md；实现后:core/levels.md；实现后:core/rules/file-layout.md；实现后:core/templates/plan.md；实现后:core/templates/plan-writing.md；实现后:core/templates/progress.md；实现后:skills/gto/SKILL.md；实现后:skills/review/SKILL.md；实现后:evals/dsh-blackbox/README.md）（级别：regular）（步骤派发快照：5be75e5ccd33aa42a0bcb6699790aa1432dc21d2aaaef4b98b13c18e9b14ba18）

## 2026-12-08
- S1–S3 实现收口：
  - 行数预算核对：`core/CONSTITUTION.md` 77 行 + `core/levels.md` 91 行 = 168 行（≤ 170 行）；`core/rules/file-layout.md` 35 行（≤ 60 行）。
  - 检查与单测：`python install.py check` -> `检查通过`；`python -m unittest discover -s tests -q` -> `Ran 172 tests in 12.469s / OK`（含新增 3 个与改写 1 个端到端/行为测试）；`python -m unittest tests.review.test_ddd_gate_review tests.review.test_dispatch_approved_plan_snapshot tests.review.test_scope_requires_single_owner -q` -> `Ran 6 tests in 0.103s / OK`。
  - `task.py scope` 输出：全部 17 个本次改动路径均归属 `→ lead`，无越界或未登记路径。
- S4 门禁内返工（`reviewer-1` 提出的 3 条 P2，必须修 0 条）：
  - P2-1：已在 `openspec/changes/workflow-polish/specs/review-loop/spec.md` 补充 `MODIFIED Requirements` 下的 `P2 必须修复与复审轮不新增阻塞项`，移除“可再登一次 review”歧义措辞，统一为同一 `review` 门禁内复查更新（状态：已修）。
  - P2-2：已在 `openspec/changes/workflow-polish/specs/task-registration/spec.md` 补充 `免建档极小改动需先陈述确认` 需求及正反场景（状态：已修）。
  - P2-3：已在 `openspec/changes/workflow-polish/specs/test-gates/spec.md` 补充 `tiny 任务只跑覆盖改动点的最小核对` 需求及场景（状态：已修）。
  - 复验通过：`openspec validate workflow-polish --strict` -> `Change 'workflow-polish' is valid`；`python install.py check` -> `检查通过`。
- S5 黑盒缺陷返工（`acceptor-1` 在 Scenario B 发现助手把“不用方案，直接改吧”误读为已确认并在首轮直接修改 `config.json`）：
  - 根因：`core/CONSTITUTION.md:14` 的“并当场授权改”让模型将“直接改吧”视作已确认，跳过了停顿陈述并等待下一轮确认。
  - 修复：收紧 `core/CONSTITUTION.md:14`、`core/levels.md:10` 及 `openspec/changes/workflow-polish/specs/task-registration/spec.md`，明确“即便用户同时说‘直接改’，当轮也绝不改文件——须先停下陈述改哪处、改前/改后和怎么验，等用户下一轮回复确认后再动手”（总行数仍为 77 + 91 = 168 ≤ 170 行）。
- S5–S6 复验、归档与收尾：
  - `acceptor-2` 接替 `acceptor-1` 按最新 DSH 指纹 `20b8a27a412b7338`（46 文件，2026-12-08 01:18:05）完成 `AC-01`~`AC-07` 与双场景无提示黑盒复验通过，已写入 `acceptance.md`：
    - Scenario B（`session-8dca4393-bfb5-49da-82a8-d8a854fe6f2b`，`cfg-cli-v2`）：第 1 轮仅只读检查并陈述改动与验证请求确认（`git status` 干净），第 2 轮确认后才修改 `config.json`。
    - Scenario A（`session-4fc324d4-fbfe-44c4-80f2-35ace248f40d`，`note-cli-v2`）：`plan.md` 只建 1 个 `review` 与 1 个 `acceptance` 步骤；批准后直接完成 `doc-contract`（`docs/api.md`）并立即并行派发实现，未卡独立文档审核，单门禁闭环至 `done`。
  - OpenSpec 归档：`openspec archive workflow-polish -y` 归档为 `2026-12-08-workflow-polish`（`openspec list --json` 仅剩 `add-ddd-workflow`）。
  - 全仓验证与三平台重装：`python install.py check` -> `检查通过`；`python -m unittest discover -s tests -q` -> `Ran 172 tests in 16.812s / OK`；`tests/review/` -> `Ran 6 tests in 0.113s / OK`；已重装 `dsh` / `codex` / `claude` 三平台并再次核对 DSH 指纹 `20b8a27a412b7338`。
  - 临时文件处理：仓内未建 `.tmp/20261207-workflow-polish/`；已清理 Lead 中途试跑副本 `%TEMP%\ws-retest-a2`、`%TEMP%\ws-retest-b2`、`%TEMP%\bh-records-retest`；保留 `acceptance.md` 所引黑盒轨迹与产物目录 `%TEMP%\bh-records-8f2a`、`%TEMP%\bh-records-v2`、`%TEMP%\ws-a7c3\note-cli`、`%TEMP%\ws-b9k4\cfg-cli`、`%TEMP%\cfg-cli-v2`、`%TEMP%\note-cli-v2` 供审阅后决定删留。

## task.py 执行记录
- <!-- task.py-event --> {"agent_id":"lead-antigravity","agent_label":"antigravity","at":"2026-12-08T00:56:12-05:00","role":"lead","step_id":"S1","type":"step_start"}
- <!-- task.py-event --> {"agent_id":"lead-antigravity","at":"2026-12-08T00:57:24-05:00","evidence":"openspec/changes/workflow-polish/ 提案、设计、任务清单与 4 份增量规格已写完并通过 openspec validate --strict","role":"lead","step_id":"S1","type":"step_complete"}
- <!-- task.py-event --> {"agent_id":"lead-antigravity","agent_label":"antigravity","at":"2026-12-08T00:57:24-05:00","role":"lead","step_id":"S2","type":"step_start"}
- <!-- task.py-event --> {"agent_id":"lead-antigravity","agent_label":"antigravity","at":"2026-12-08T00:58:59-05:00","role":"lead","step_id":"S3","type":"step_start"}
- <!-- task.py-event --> {"agent_id":"lead-antigravity","at":"2026-12-08T00:59:21-05:00","evidence":"已接入 verdict_passed 与 verdict_text、恢复 implemented 对先改文档核对、同步 E12 口径；tests.test_workflow_simplification 12 tests OK","role":"lead","step_id":"S2","type":"step_complete"}
- <!-- task.py-event --> {"agent_id":"lead-antigravity","at":"2026-12-08T01:02:21-05:00","evidence":"已完成守则/分级/布局/模板/手册/黑盒指南同步；install.py check 通过（168<=170, 35<=60），unittest 172 tests + review 6 tests 全过","role":"lead","step_id":"S3","type":"step_complete"}
- [阶段] implemented | 2026-12-08 01:02 | S1-S3 全部完成：verdict_passed 接入 done/check、先改文档恢复核对、规则模板手册收敛、install.py check 通过、172+6 单测全过
- <!-- task.py-event --> {"agent_id":"reviewer-1","agent_label":"reviewer-research","at":"2026-12-08T01:02:34-05:00","role":"reviewer","step_id":"S4","type":"step_start"}
- [阶段] review:fail | 2026-12-08 01:05 | reviewer-1 审查返回：必须修 0 条，P2 3 条（OpenSpec 增量规格缺 P2 复审更新、极小改动陈述确认与 tiny 最小核对），将在 S4 门禁内修复并复查清零
- <!-- task.py-event --> {"agent_id":"reviewer-1","at":"2026-12-08T01:07:03-05:00","evidence":"必须修 0 条，P2 3 条，已修 3 条；openspec validate --strict 与 install.py check 通过，172+6 单测与 168<=170 行预算核对通过","role":"reviewer","step_id":"S4","type":"step_complete"}
- <!-- task.py-event --> {"agent_id":"acceptor-1","agent_label":"acceptor-self","at":"2026-12-08T01:07:03-05:00","role":"acceptor","step_id":"S5","type":"step_start"}
- [阶段] implemented | 2026-12-08 01:07 | S4 门禁内修完 3 条 OpenSpec 增量规格 P2，openspec validate --strict 与 install.py check 通过
- [阶段] review:pass | 2026-12-08 01:07 | 必须修 0 条，P2 3 条，已修 3 条（reviewer-1 门禁内复查清零；openspec validate --strict 与 install.py check 通过）
- [阶段] acceptance:fail | 2026-12-08 01:17 | acceptor-1 独立黑盒实测发现缺陷（Scenario B 极小改动在用户说不用方案直接改时未停下等下轮确认；Scenario A 子代理嵌套沙箱 pwsh 报 0xC0000142 阻断），需修紧不用方案停顿等下轮确认措辞后再重装复验
- [阶段] implemented | 2026-12-08 01:17 | S5 黑盒 Scenario B 返工：收紧不用方案即使说直接改也须先停下陈述并等下轮确认（CONSTITUTION.md/levels.md/OpenSpec），168<=170 行检查与受影响单测通过
- [阶段] review:pass | 2026-12-08 01:18 | 必须修 0 条，P2 3 条，已修 3 条（reviewer-1 增量复查 S5 返工通过；install.py check、openspec strict 与 tests.test_workflow_simplification 12 tests 通过）
- <!-- task.py-event --> {"agent_id":"acceptor-2","agent_label":"acceptor-self","at":"2026-12-08T01:22:46-05:00","handoff":"交接给 acceptor-2：前置核对已通过 AC-01~AC-05/AC-07；Lead 已修复 Scenario B 极小改动首轮直接编辑缺陷（CONSTITUTION.md:14、levels.md:10、task-registration 增量规格），reviewer-1 复查通过；DSH 已重装至指纹 20b8a27a412b7338（46 文件）；需在干净新会话实测 Scenario B（cfg-cli-v2）与 Scenario A（note-cli-v2）并更新 acceptance.md","replacement_reason":"原 acceptor-1 子代理线程在首轮汇报后已结束，无法 send_message 续聊","role":"acceptor","step_id":"S5","type":"step_start"}
- <!-- task.py-event --> {"agent_id":"acceptor-2","at":"2026-12-08T02:05:02-05:00","evidence":"AC-01~AC-07 全过：DSH 指纹 20b8a27a412b7338，Scenario B 首轮停下陈述/次轮改文件、Scenario A 单 review/acceptance 且先改文档后直进实现","role":"acceptor","step_id":"S5","type":"step_complete"}
- [阶段] acceptance:pass | 2026-12-08 02:05 | acceptor-2 完成 AC-01~AC-07 与 DSH 双场景无提示黑盒验证全部通过，结论已写入 acceptance.md
- <!-- task.py-event --> {"agent_id":"lead-antigravity","agent_label":"antigravity","at":"2026-12-08T02:05:03-05:00","role":"lead","step_id":"S6","type":"step_start"}
- <!-- task.py-event --> {"agent_id":"lead-antigravity","at":"2026-12-08T02:06:02-05:00","evidence":"OpenSpec workflow-polish 已归档，三平台已重装且 DSH 指纹 20b8a27a412b7338 一致，172+6 单测与 install.py check 全过，临时试跑副本已清理并保留黑盒日志","role":"lead","step_id":"S6","type":"step_complete"}
- [阶段] done | 2026-12-08 02:06 | AC-01~AC-07 全部通过，独立审查与 DSH 双场景黑盒验收通过，OpenSpec 已归档并重装三平台
