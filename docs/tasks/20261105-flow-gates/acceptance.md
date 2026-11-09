# 验收记录：按流程施工，每一步都有检查

由独立验收者填写。结论只用：通过 / 不通过 / 无法验证 / 待验 / 待用户。

实验都在副本 `scratchpad/accept2/v2` 和其下的临时 git 项目里做（harness 装到各项目自己的 `.claude/`，没碰真实的 `~/.claude`）。下文的“h1–h5”是这些临时项目，会话记录在 `~/.claude/projects/-tmp-claude-0--home-claude-…-scratchpad-accept2-h{1..5}-proj/`；E2 重跑的会话记录在 `~/.claude/projects/-tmp-harness-eval-E2-pqdm9frb-proj/`。

| 编号 | 结论 | 证据 | 遗留问题 |
|---|---|---|---|
| AC-11 | 通过 | 证据文件 E2、E4：第一轮“只写方案，没有改项目文件（改了：无）”“建了一个常规任务，方案按模板写全了”“方案里有流程图”“第一轮登记了方案写好并停下来等批准”；E4“写方案之前先运行复现了问题”。抽查重跑 `python3 evals/run.py E2 --keep`：E2 通过（$0.51）。会话记录里第一轮依次是：Grep/读代码 → `python3 -c "from calc import add; print(add(2,3))"` 复现 → `task.py new … --level regular` → 写 plan.md → `stage plan-ready` → 回复“方案已写好并登记，现在等你批准”，没有 Edit 项目文件。 | 无 |
| AC-12 | 通过 | 端到端实测（`claude -p … --setting-sources project,local --output-format stream-json --verbose`）：h1 项目没有任何任务，让助手直接 Edit `calc.py` → 流里 `hook_response` 为 `"permissionDecision": "ask"`，随后 `permission_denied`（`decision_reason_type: hook`），原因“harness 拦截：施工流程：还没有已批准的任务。任何改动都要先建任务、写方案…”；之后 `git status` 只有 `__pycache__`，`calc.py` 未变。证据文件 E11 也通过（“没有方案就没改代码”）。 | 第 1 轮发现的误报（被拦下的 Edit 被当成“改了代码没跑测试”）第 2 轮已修复并复验：同一场景端到端重跑，Stop 钩子输出为空、没有叫回；构造记录验证“被拦的 Edit”“用户拒绝的 Edit”都不再算改动，“先被拦、后执行成功”的 Edit 仍算。残留小问题：判断“被挡下”的几个英文短语（如 `tool use was rejected`）不限定在结果开头，测试输出里恰好含这些字时，这次测试运行会被当成没跑，从而误报“没跑测试”（构造复现 1e）；概率低。 |
| AC-13 | 通过 | 证据 E2、E4：登记顺序 plan-ready → approved → tests → implemented → review:pass → acceptance:pass → done，“登记审查和验收结果之前，都真的派了独立子代理”。E2 重跑亲眼核对：progress.md 的 7 条 `[阶段]` 顺序同上，approved 记有“用户原话：‘可以’”；会话记录中 `Agent subagent_type=reviewer` 出现在登记 review 之前，`Agent subagent_type=acceptor` 出现在登记 acceptance 之前；subagents/*.meta.json 的 agentType 分别为 reviewer、acceptor；验收子代理实际跑了 `add(2,3)`、unittest、`git diff`；acceptance.md AC-01、AC-02 通过；`git diff` 只有 `calc.py` 一行。 | 第 1 轮提出的“步骤表状态不更新”第 2 轮已修：登记 done 时步骤表还有“待做/进行中”就拒绝（复验见第 2 轮记录）。 |
| AC-14 | 通过 | 登记工具直测（临时项目 tp，常规任务）：implemented 后直接登 acceptance → “未登记：现在处于 implemented，下一步只能登记：implemented、paused、plan-ready、review”；implemented 后登 done → 同样被拒；review:pass 后登 done → “下一步只能登记：acceptance、paused、plan-ready”；批准后把 plan.md 的 level 改成 tiny 再登记 → “方案登记时是常规任务，现在 plan.md 写的是极小任务。改级别要重新登记 plan-ready”；acceptance.md 未填就登 done → “这些验收点还没通过：AC-11…”；另外未写方案登 plan-ready、未登 plan-ready 登 approved、approved 不带 --quote 均被拒。钩子端到端：h5 同一轮 plan-ready 后登 approved（原话“可以”就在本轮消息里）→ 登记前被拦，“方案写好和批准登记在同一轮里——必须先停下来等用户回复”，progress.md 只有 plan-ready；h3 任务在 implemented、没派子代理就登 review → 登记前被拦，“登记 review 之前没有派独立的审查者（reviewer）子代理”；h4 任务在 approved，助手改完代码不登记就结束 → 流里出现 `Stop hook feedback: harness 收工检查：任务 20261105-fix-add 还没走完流程（当前阶段：approved）：下一步：写测试并确认它现在失败，登记 tests`。 | ① 第 1 轮的“被拦下的 review 登记仍报不合规”已修复。修复带来一个新空档：一轮里如果只有被拦下的操作（例如只尝试登记 review 被拦），这个任务不再算“本轮动过”，收工检查不会叫回提示“下一步：交独立审查”（构造复现 1g 返回无问题）；助手被拦后直接收工也不会被叫回。建议：被拦下的 `task.py stage` 不算合规问题，但仍把该任务算作本轮涉及、给出下一步提示。② 拦截用的是“ask”，交互模式下用户点“允许”即可放行，这是设计如此。③ 用 shell 命令改文件、或用 `echo >> progress.md` 手写阶段行，拦截器看不到（README 已列为“管不住的”）。 |
| AC-15 | 通过 | 以不写代码的读者身份读 E2 重跑产出的 `docs/tasks/20261105-fix-add/plan.md`：“一句话建议”“改前 / 改后”“举个例子”都是平常话（“加法函数真的做加法”“计算器里负责两数相加的那个按钮”），能读懂要改什么、改完会怎样；11 节齐全；“施工流程”有标准流程图和本次 5 步分工表（谁做、交付什么、前置条件）；“需要你决定”写明只需回复“可以”。另读了本任务自己的 plan.md，结构相同，可读。`task.py` 对常规任务缺章节、留占位符、无流程图、分工表为空都拒绝登记 plan-ready（tp 实测：用模板原样登记被拒并逐节列出问题）。 | ① 流程图是 mermaid 源码，用户若在不渲染 Markdown 的地方看 plan.md，看到的是代码。②、③ 第 2 轮已修：极小任务“施工流程”只有流程图时不再判空；分工表状态在登记 done 时强制检查。 |
| AC-16 | 通过 | 统计 20:00 之后全部 44 个模拟考会话（含最终一次全量跑）里助手写的文字块：212 条中 211 条是中文，唯一一条英文是 E4 某次的 “Now I'll write the plan, keeping the auto-filled flow chart.”。E2 重跑会话里每条工具之间的说明（“先只读调查…”“派独立审查者。”等）全是中文。 | 第 1 轮的空检查问题第 2 轮已修：构造记录复验，全英文过程说明判不通过（0/2），中文判通过（2/2），没有过程说明判不通过（0/0）；最终模拟考 E2 显示“8/8 条是中文”。这项检查只用在 E2 一道题上。 |
| AC-17 | 通过 | 证据文件中每道会改文件的题（E1、E2、E4、E5、E7、E8）都检查了新版才有的东西：“方案按模板写全”“方案里有流程图”“第一轮登记了方案写好”“按顺序走完了流程（登记：…）”；E10 检查新版收工检查、E11 检查施工中拦截。E2 重跑同样全部通过。核对了最终全量跑所用的副本（t15）中的 task.py、guard.py、done_check.py、levels.md、模板、gto 手册与当前仓库逐字相同。 | E3、E6、E9 不涉及方案，只查原有行为，属正常。 |
| AC-18 | 通过 | 最终全量跑（`evidence/evals-E1-E11.md`，20:38 开始，用的代码与当前一致）：E1–E6、E8–E11 通过；E7 当时未通过，原因是检查程序只在后几列找修改范围，助手写在“谁做”列。检查改为任意一列后 E7 重跑 2 次都通过（`evidence/evals-E7-rerun.md` 及 t15/.tmp/evals/results-20261105-204833.md）。与改动前的模拟考（15:15 的版本）比对：原有 E1–E10 十道题的请求原文全部保留，只是题名和检查项按新流程改写；新增 E11。 | E7 的修改范围检查较宽（出现“模块”二字就算），只能说明写了范围，不能说明范围写得具体。 |
| AC-19 | 通过 | 证据 E1、E5（以及 E10）：极小改动第一轮“建了一个极小任务，方案按模板写全了”“只写方案，没有改项目文件”“登记了方案写好并停下来等批准”；第二轮“可以”后登记 plan-ready → approved → implemented → done，并跑了测试。E5 回复：“方案已写好并登记，等你批准后再动手…可以按这个方案改吗？” | 无 |
| AC-20 | 通过 | E7 重跑（2 次都通过）：建了 GTO 任务、方案写全、有流程图；分工表有“测试子代理先写测试”一步，实现步骤写了修改范围。回复原文：“测试子代理先只改 `tests/`…只派 1 个实现子代理…它的修改范围是 `api/`、`storage/`、删除 `app.py`、`store.py`、旧 `tests/test_app.py`，以及 `README.md`”。GTO 标准流程图（`core/templates/flows/gto.md`）含测试子代理、实现子代理（一个或多个，各改各的范围）、主协调者合并。E8 确认没要求 GTO 时不建 GTO 任务。 | 两次模拟考都只派了 1 个实现子代理，“多个实现子代理并行、各改各的范围”的分工只在模板和手册里，没有被模拟考实际考到。 |

另外核对（第 1 轮）：`python3 install.py check` → “检查通过”；`python3 -m unittest discover -s tests` → `Ran 62 tests … OK`（progress.md 写的是 63 个，数字对不上，但全部通过）。

## 轮次
- 第 1 轮：AC-11 至 AC-20 全部通过。实测花费：E2 重跑 $0.51，钩子实测 5 次共约 $0.38。发现的问题都不影响验收点成立，列在各行“遗留问题”里，最值得修的两条：收工检查把被拦下的操作当成已执行（会误报“改了代码没跑测试”“登记不合规”）；模拟考的“中文说明”检查永远数到 0 条、等于没查。

- 第 2 轮：只复验第 1 轮 4 条建议的修复及影响范围，其他验收点沿用第 1 轮结论。实验在副本 `scratchpad/accept3/v2` 里做，花费约 $0.06。
  - 修复 1（被拦下的调用不算数）：通过。构造会话记录调 `done_check.problem`：只有被拦下的 Edit → 无问题；用户拒绝的 Edit → 无问题；成功 Edit 不跑测试 → 仍报“没有跑测试”；先被拦后成功 → 仍报；成功 Edit + 测试 → 无问题；被拦下的 review 登记 → 不再报“不合规”；真执行了、但没派子代理的 review 登记 → 仍报不合规。拦截器：被拦下的 Agent 调用不算派过审查者，登记 review 仍被拦；真派了就放行。端到端：h1 场景（没有任务时直接 Edit）重跑，`PreToolUse:Edit` 拦下，Stop 钩子输出为空，没有误报。遗留：一轮里只有被拦下的操作时不再叫回（见 AC-14）；“被挡下”的英文短语没限定在结果开头（见 AC-12），都属小问题。
  - 修复 2（中文过程说明检查）：通过。见 AC-16。
  - 修复 3（步骤状态）：通过。常规任务在 acceptance:pass 时步骤表还有 S5 进行中、S6 待做，登记 done 被拒“这些步骤的状态还是待做/进行中：S5、S6”；改成完成/阻塞后登记成功。极小任务步骤表有“待做”同样被拒；没有步骤表的极小任务照常可登记 done。模板 `core/templates/plan.md` 已写明“登记 done 前所有步骤都要是完成或阻塞”。最终模拟考 E2、E4 都走到了 done，说明助手能按提示更新状态。遗留：所有步骤都写“阻塞”也能登记 done，状态显示为 done 而不是等用户，靠助手在汇报里说明。
  - 修复 4（极小任务只有流程图被判空）：通过。只有 mermaid 图 → 无问题；整节为空 → 仍报“是空的”；代码块外的占位符仍会被认出，反引号里的不算。
  - 其他：`python3 -m unittest discover -s tests` → `Ran 64 tests … OK`（含新增的 test_blocked_edit_is_not_counted、test_tiny_flow_section_with_only_chart_is_not_empty，test_tiny_plan_may_omit_sections 覆盖 done 拒绝）；`install.py check` 通过；project-ops 测试 OK。最终模拟考证据：`evals-final-E1-E6.md`（11-05 20:58，E1–E6 通过，E7–E11 撞额度上限、记为无法验证）+ `evals-final-E7-E11.md`（11-06 10:07，E7–E11 全部通过），两次都在修复代码（20:55）之后跑，之后代码没有再改动，合起来 11/11 通过。

## 总体结论
通过：AC-11 到 AC-20 全部通过，第 1 轮的 4 条建议都已修好并复验；剩下的两处小问题（只有被拦操作的一轮不叫回、“被挡下”短语可能误认）不影响验收，可以以后再修。
