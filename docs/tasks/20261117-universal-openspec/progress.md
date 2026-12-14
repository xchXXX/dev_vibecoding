# 进度记录：把 OpenSpec 规则与技能并入 harness，三平台默认加载

只追加，不改写旧条目。每条一个日期标题，写：做了什么、发现的问题、决定、阻塞、偏离方案处。

## 派发记录

每次派发一行：批次 / 角色编号与实际代理 / agentId 是否与上批一致 / 任务 / 写范围 / 前置条件 / 结果。单批单轮至少写一次。实际代理记“角色编号 + agentId + label”（headless 的 subagent 没有 name 参数，不能拿 UUID 或角色编号冒充实际名）。同一角色只建一次，第二批必须续用原 agentId；换人才用 `-2` 后缀并在下面写明原因。

| 日期 | 批次 | 角色编号 | 实际代理（id/标签） | agentId 与上批一致 | 任务 | 写范围 | 前置条件 | 结果 |
|---|---|---|---|---|---|---|---|---|

## 测试与门禁

- 测试证据：命令 / 范围 / 结果 / 代码版本（提交号，或“未提交改动 + 时间”）。同一条命令同一版代码只记一次，别人直接复用；代码改了旧结果作废，下次门禁只补跑一次。登记 `tests`/`implemented` 前核对新增用例数和计数命令输出（例如 `Ran N tests`）。
- 确认红：命令写“只跑新增测试文件/新增用例”（`unittest -p`/`-k` 或直接新文件），不许用 `discover` 全量；开工前不跑全量基线。
- 全量门禁：在哪个门禁点跑的（最终验收前 / 改共享契约的批次收口）、执行人、次数、命令、代码版本或哈希、结果。全量由 Lead 执行一次（可委托一人但只一次），审查和验收复用记录（口径见《任务分级与施工流程》“测试与门禁”）。
- 证据时间用实际运行时间或文件哈希，不写近似整分钟值。
- 范围归属：每批收口 `task.py scope <任务目录> <改动路径...>` 的输出（路径→角色），以及没有归属的说明。

## AI 轨迹测试

- harness 指纹（安装时间 + 文件哈希摘要）、安装/重装时间与备份路径：
- 测试场景、任务提示位置、轨迹/产物位置：
- 逐条判定与限制；环境不可用写“无法验证/待用户”：

## 审查者与 P2

- 审查者身份（角色编号与实际代理名）、验收者；第几批第几轮、复查范围。
- 复查轮次：P2 修完后原审查者复查，结果登记 `review`（review:pass 之后可再登一次 review 表示复查），写清第几轮、复查范围和结论。
- P2 清单：编号、问题、发现轮次、状态（已修 / 用户决定另立新任务号）。done 前清零。

## 用户决定与后续任务

- 用户决定：
- 后续任务：`done` 之后的行为改动新建 tiny 或 regular 任务，在这里写新任务号。

## 2026-11-17
- 建立任务文件。
- [阶段] plan-ready | 2026-11-17 22:39 | 方案：把 OpenSpec 触发规则并入 core、7 个技能纳入 skills、三平台附录写 --tools，安装器加断言；旧 .agents 改为指针；DSH/Codex 黑盒验收（级别：regular）
- [阶段] approved | 2026-11-17 22:42 | 用户批准方案：按建议保留旧 .agents 并改为指针；7 个技能 vendored 进 harness；三平台同步安装（用户原话：“按你的建议，批准”）（要同步的文档：先改:core/CONSTITUTION.md；先改:core/rules/openspec.md；先改:skills/openspec-workflow/SKILL.md；先改:platforms/dsh/appendix.md；先改:platforms/claude/appendix.md；先改:platforms/codex/appendix.md；实现后:README.md；先改:openspec/changes/openspec-in-harness/）（级别：regular）
- 派发：step2-3 → impl-core / 实际代理 impl（同一持久代理）；写 core/skills/platforms/tests/README；任务是复制 OpenSpec 7 技能、加 core/rules/openspec.md、三平台 --tools 口径、安装器断言；不安装真实平台、不跑 headless。
- [阶段] tests | 2026-11-17 22:51 | 新增 test_openspec_rules_and_skills_install_on_all_platforms；三平台临时安装规则+7技能断言；128 tests OK（原127+1）
- [阶段] implemented | 2026-11-17 22:51 | OpenSpec 并入 harness 完成：core 短规则+rules/openspec.md、7技能、三平台附录、install.py 断言；install check 通过、128 tests OK、三平台临时安装核对；真实三平台已安装（22:49）；DSH 黑盒走 OpenSpec，Codex smoke 因模型不支持待记限制
- 真实三平台安装：DSH `~/.dsh`（备份 `20261117-224923-096656`，指纹 3f30143b9d57dd9b，42 文件，22:49:23）；Claude `~/.claude`（备份 `20261117-224923-271991`）；Codex `~/.codex`（备份 `20261117-224923-432803`）。三平台都有 `harness/rules/openspec.md`、7 个 `openspec-*` 技能、入口含 OpenSpec。
- 旧全局规则：`C:\Users\Laptop\.agents\AGENTS.md` 已改为指针（备份 `.bak-20261117`），不再维护第二份。
- DSH 黑盒（新会话）：`work-45323964\todo-app`，只给业务提示；AI 加载 `openspec-workflow`、跑 `openspec list --json` 得 root null、未擅自 init、问用户是否 `openspec init --tools dsh`；未写文件。轨迹 `.tmp/openspec-blackbox-no-root.jsonl`。
- Codex smoke：`codex exec` 因本机 model `gpt-6.2-astra`（及 gpt-5-codex）不支持 ChatGPT 账号失败，未进入回答；记“无法验证：模型不支持”，静态安装已核对。证据 `.tmp/codex-openspec-smoke*.txt`。
- judge task-16 PASS：DSH 行为通过、三平台静态安装通过、Codex 运行时无法验证但非规则失败；必须修 0、P2 未修 0。报告 `.tmp/blind-judge/report-task16.md`。
- AC-04 已有 OpenSpec 根黑盒：项目 `work-41624118\todo-app`（openspec init 已建 root），新会话读到现有 root、加载 openspec-workflow、未建第二个根、停在需求澄清/准备 explore/propose、无产品文件写入；judge task-19 AC-04 通过、P2 0。轨迹 `.tmp/openspec-blackbox-existing-root.jsonl`，报告 `.tmp/blind-judge/report-task19.md`。
- reviewer task-17 首轮不通过：M1 任务状态非法、M2 AC-04 缺轨迹、P2 6 条（scope/角色表、Codex 限制、测试覆盖、README 预算、127/128、ADOPTED 文档）。已修：M1 状态改完成；M2 补 existing-root 轨迹；P2-1 角色表/写范围修正，`task.py scope` exit 0；P2-3/4/6 测试扩到 hash/内容/`--tools`/adoption，README 补预算例外和 ADOPTED 说明；P2-5 改 128；P2-2 Codex 运行时限制留给验收。
- 测试更新：task-18 新增 adoption 用例，`Ran 129 tests OK`；`install.py check` 通过；`task.py check` 通过；DSH `verify-harness` 一致（3f30143b…，42 文件，22:49:23）。
- [阶段] review:fail | 2026-11-17 23:18 | reviewer task-17 首轮不通过：M1 任务状态非法、M2 AC-04 缺轨迹、P2 6 条（scope/角色表、Codex 限制、测试覆盖、README 预算、127/128、ADOPTED 文档）
- [阶段] implemented | 2026-11-17 23:18 | 返工完成：M1 状态修正、M2 补 existing-root 黑盒、P2-1 角色/scope 修正、P2-3/4/6 测试与 README、P2-5 128、P2-2 Codex 记限制；129 tests OK；task.py check/scope/install check/指纹通过
- [阶段] review:pass | 2026-11-17 23:18 | reviewer 复查通过：M1/M2 已解决；P2-1/3/4/5/6 落实；P2-2 Codex 运行时记无法验证/待用户；必须修 0、P2 未修 0；可以交 acceptor
- [阶段] acceptance:pass | 2026-11-17 23:22 | acceptor 最终黑盒验收通过：AC-01/03/04/05/06/07 通过；AC-02 Codex 运行时因模型/账号 400 无法验证（待用户）；静态安装/轨迹/129 单测/P2 0；归档待步骤10
- 归档：`openspec archive openspec-in-harness --yes` → `2026-11-17-openspec-in-harness`；`openspec validate --all` 8 passed/0 failed（task-registration/test-gates 两条既有 Purpose warning）；change tasks.md 11/11 全勾。
- 限制：AC-02 Codex 运行时需用户换可用账号/模型后补 smoke；旧 `~/.dsh/openspec-home/WORKFLOW.md` 未删（已无引用）；黑盒轨迹 JSONL 前部混入 stderr banner（事件完整可解析）；headless 轨迹不含提示原文（由 Lead 提供业务提示）。
- [阶段] done | 2026-11-17 23:25 | 全部完成：OpenSpec 规则并入 core、7 技能随 harness 安装、三平台真实安装并静态核对；DSH 无根/已有根黑盒通过；Codex 运行时待用户补；独立审查/验收通过；P2 未修 0；OpenSpec 归档并 validate 通过；未提交、未推送
