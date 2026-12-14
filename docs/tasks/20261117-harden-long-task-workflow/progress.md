# 进度记录：长任务协作：固定角色、审查闭环与测试门禁

只追加，不改写旧条目。每条一个日期标题，写：做了什么、发现的问题、决定、阻塞、偏离方案处。

## 2026-11-17
- 建立任务文件。
- [阶段] plan-ready | 2026-11-17 03:58 | 施工方案已写好：固定角色与命名、审查者写失败测试、全量两处门禁且不重复跑、regular batch 节点、任务不重复跑；4 个能力提案已建并 validate 通过（级别：regular）
- [阶段] plan-ready | 2026-11-17 04:03 | 按用户意见更新：本次是普通任务（regular 单批），不采用 GTO，避免用 GTO 流程修改 GTO 规则本身；验收改为黑盒场景：独立临时项目与干净安装目录，可执行场景实际跑命令，文本场景核对安装产物并标注无法行为验证的部分（级别：regular）
- [阶段] plan-ready | 2026-11-17 04:06 | 按用户决定更新：本任务先做，add-ddd-workflow 后续 rebase；角色表校验与 scope 子命令本期一起做；Claude hook 同审查者校验不在本任务；验收保持黑盒场景（级别：regular）
- [阶段] approved | 2026-11-17 04:06 | 用户批准开工：本任务先做，角色表校验与 scope 子命令本期一起做（用户原话：“先做这个任务。角色表校验和 scope 子命令：本期一起做。”）（要同步的文档：先改:core/CONSTITUTION.md；先改:core/levels.md；先改:core/templates/plan.md；先改:core/templates/plan-writing.md；先改:core/templates/progress.md；先改:core/templates/flows/regular.md；先改:skills/gto/SKILL.md；先改:skills/review/SKILL.md；先改:platforms/dsh/appendix.md；先改:platforms/claude/appendix.md；先改:platforms/codex/appendix.md；实现后:README.md）（级别：regular）
- 派发：lead → impl，批次 1（本次唯一批），任务：步骤 2 先改行为规则文档 → 步骤 3 写失败测试 → 步骤 4 实现 task.py → 步骤 6 对账与 README；写范围 core/、skills/、platforms/、tests/、README.md；不写 docs/tasks/ 与 openspec/；结果回报按“改了什么/测试命令与结果/自检 diff”。
- 接手：impl 由 `impl` 持久代理执行，Lead 只做登记、门禁、审查验收组织和汇报；本任务不采用 GTO。
- [阶段] tests | 2026-11-17 04:16 | 新增用例先失败：regular batch 被拒/无 scope 子命令/角色表未校验；实现前全量 5 failed、2 errors；证据 .tmp/impl-tests-first-fail.txt、.tmp/impl-full-first-fail.txt
- [阶段] implemented | 2026-11-17 04:16 | 实现完成：install.py check 通过；unittest 121 OK（PYTHONUTF8=1）；CONSTITUTION+levels=156/170、gto=57、review=80；scope 冒烟命中/越界正确；证据 .tmp/impl-full-final.txt
- [阶段] review:fail | 2026-11-17 04:29 | 第 1 轮审查不通过：必须修 4 条（M1 验收角色自相矛盾、M2 Claude 只读却要求自己跑 git/测试、M3 GTO 步骤 owner 与新校验冲突、M4 OpenSpec tasks.md 未勾选），建议修 5 条；task.py 行为实测正确
- Lead 处理：OpenSpec tasks.md 已勾 1.x–4.2、5.1–5.2（5.3–5.5 属步骤 9 未执行，保持未勾）；review-loop spec 改为审查者/验收者分开、Claude 平台 git 原文由 Lead 转交；test-gates spec 改为全量由主协调者负责执行一次；design 迁移说明改为“进行中 GTO 任务重新 plan-ready/check 会要求补角色表”；plan AC-09 改为核对 levels 和 progress 模板。
- 派发返工：lead → impl（批次 1），范围：M1 验收角色、M2 Claude 降级、M3 GTO 角色编号、P2-1 模板退化、P2-2 scope/测试归属、P2-3 文本一致性、P2-4 测试质量；P2-5 冻结；不写 docs/tasks、openspec、plan；先把新增用例确认失败再改。
- [阶段] implemented | 2026-11-17 04:36 | 返工完成：M1 验收角色分离、M2 Claude 只读降级、M3 GTO 角色编号、P2-1 模板退化、P2-2 scope/测试归属、P2-3 文本一致性、P2-4 测试质量已改；install.py check 通过（157/59/81）；unittest 125 OK；先失败证据 .tmp/impl-r2-tests-first-fail.txt；证据 .tmp/impl-r2-full-final.txt；P2-5 冻结
- 对账修正（不在原“要同步的文档”清单内）：`core/templates/flows/gto.md` 旧“跑全部测试”口径改为按门禁点（否则与 gto 手册冲突）；`platforms/claude/agents/reviewer.md` 过期条款编号修正；均为对账期文档修正，属实现与规则一致性所需。
- 派发复查：lead → reviewer（原审查者），只复查 M1–M4、P2-1/P2-2/P2-3/P2-4 与新增用例；diff 范围：core/levels.md、core/templates/{plan,plan-writing,progress}.md、core/templates/flows/{regular,gto}.md、core/tools/task.py、skills/{gto,review}/SKILL.md、platforms/{dsh,claude,codex}/appendix.md、platforms/claude/agents/reviewer.md、tests/test_harness.py；测试证据 .tmp/impl-r2-full-final.txt（125 OK）；M4 由 Lead 修 tasks.md。
- [阶段] review:pass | 2026-11-17 04:41 | 第 2 轮增量复查通过：必须修 0 条，建议修 5 条（P2 冻结：gto 流程图 batch 节点、全量执行人措辞、红测试执行人 spec/design 同步、regular 无角色表文字、只读审查者落盘路径/AC-09 澄清）；M1-M4 与 P2-1~P2-4 已复验
- [阶段] acceptance:fail | 2026-11-17 04:48 | 第1轮黑盒验收不通过：AC-11 缺测试锁行为不锁内部展示步骤的要求；AC-12 模拟考因 Claude OAuth 登录过期无法验证，已记录；其余 AC 通过
- [阶段] implemented | 2026-11-17 04:49 | AC-11 返工完成：plan-writing 补测试锁行为/契约、不锁内部展示步骤或手写计数；install.py check 通过；unittest 125 OK；已重新安装 .tmp/accept-dsh 供验收复验 AC-11
- 最终门禁证据：install.py check 通过；unittest 125 OK（.tmp/impl-r2-full-final.txt）。受影响模拟考 13 题已执行，但 Claude OAuth 会话过期，13 题全部“助手没跑起来、无法验证”（不是代码失败），记录 .tmp/evals/results-20261117-044250.md；按方案注明“模拟考无法验证”，不冒充通过。
- 派发验收返工：lead → impl（批次 1），只改 `core/templates/plan-writing.md` 一处，补“测试锁行为/契约，不锁内部展示步骤或手写计数”；范围外不动。
- 验收第 1 轮其他结论：AC-01/02/03/04-10 通过；AC-03 覆盖 scope 目录无斜杠；AC-12 其他证据通过（install check、unittest 125、干净安装无 hooks）。
- [阶段] acceptance:pass | 2026-11-17 04:50 | 第2轮独立黑盒验收通过：AC-01到AC-12全部通过；AC-11返工后复验通过；AC-12模拟考因OAuth过期无法验证已记录；P2冻结项不阻塞
- 归档：`openspec archive harden-long-task-workflow --yes` → 归档为 `2026-11-17-harden-long-task-workflow`；主 specs 四个能力 `openspec validate --all` 通过（5 项，含 add-ddd-workflow 的变更）；归档后 `task.py check` 通过。
- 冲突记录：在 `docs/tasks/20261113-add-ddd-workflow/progress.md` 写明本任务先做、该任务后续 rebase 本任务对 `task.py`、`plan.md`、`plan-writing.md`、`levels.md` 的改动。
- [阶段] done | 2026-11-17 04:51 | 任务完成：规则文本、task.py 角色表/scope/batch、测试与平台附录已实现；独立审查 2 轮、黑盒验收 2 轮通过；OpenSpec 归档为 2026-11-17-harden-long-task-workflow；模拟考因 Claude OAuth 过期无法验证已记录；未提交、未安装到真实 ~/.dsh
- P2 移交：R-1 `flows/gto.md` batch 节点、R-2 全量执行人措辞、R-3 红测试执行人、R-4 regular 角色表口径、R-5 只读审查者测试落盘、P2-5 门禁去重，全部移交 `docs/tasks/20261117-blackbox-ai-trajectory`；该任务已修复并重装，AI 轨迹测试已在那边补做。
