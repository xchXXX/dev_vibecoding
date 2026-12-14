# 验收记录：把 OpenSpec 规则与技能并入 harness，三平台默认加载

由独立验收者（acceptor，未参与实施）填写。结论只用：通过 / 不通过 / 无法验证 / 待验 / 待用户。

验收时间：2026-11-17 23:18–23:26；项目根 `D:\prj\harnesss\dev_vibecoding`；Windows；Python 3.12（`PYTHONUTF8=1`）。
依据：已批准方案 `docs/tasks/20261117-universal-openspec/plan.md` AC-01~AC-07、`openspec/changes/openspec-in-harness/`；只读产品/规则，只写本文件与 `.tmp/acceptance/`；未跑 headless。

| 编号 | 结论 | 证据 | 遗留问题 |
|---|---|---|---|
| AC-01 | 通过 | 三平台真实安装（22:49:23 批次）逐项核对：`harness/rules/openspec.md` SHA256 与仓库 `9714A646FD70B088…` 一致（DSH/Claude/Codex）；7 个 `openspec-*` 技能 SKILL.md 逐平台与仓库 hash 一致；入口（`~/.dsh/AGENTS.md`、`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`）均含 OpenSpec 短规则与 `openspec init --tools dsh|claude|codex`。另用临时 target 复装三平台一次：rules 存在、7 技能、入口含 `--tools <p>`（`.tmp/acceptance/evidence-install-20.txt`） | 无 |
| AC-02 | 无法验证 | 静态安装已通过（同 AC-01：入口含 OpenSpec、rules/7 技能齐全）；Codex 新会话运行时两次都因本机 model/账号 400 失败：`The 'gpt-6.2-astra' model is not supported when using Codex with a ChatGPT account`（第二次 `gpt-5-codex` 同样），未进入回答，无法验证会话是否加载 OpenSpec 规则。证据 `.tmp/codex-openspec-smoke.txt`、`smoke2.txt`、`.tmp/blind-judge/report-task16.md` §3 | 待用户：不能拿静态安装当通过，需换可用账号/模型后补一次 Codex smoke（judge 同样记环境限制，非规则失败） |
| AC-03 | 通过 | 轨迹 `.tmp/openspec-blackbox-no-root.jsonl`（新会话 `session-e79ea7c6…`，cwd `work-45323964\todo-app`，mtime 22:50:40 晚于安装 22:49:23）：加载 `openspec-workflow`、读安装后 `~/.dsh/harness/rules/openspec.md`、`openspec list --json` 得 `"root": null`、thinking 明确“root null 先问用户、不擅自创建”、final 明确问是否 `openspec init --tools dsh`；tool 序列无 write/edit；项目目录无 `openspec/`，git status 仅测试运行产生的 `__pycache__/`。judge task16 §1 PASS | 轨迹前部混入 2 行 stderr banner（限制见下） |
| AC-04 | 通过 | 轨迹 `.tmp/openspec-blackbox-existing-root.jsonl`（新会话 `session-972e03cc…`，cwd `work-41624118\todo-app`，mtime 23:10:52）：`openspec list --json` 输出 `"root": {"path": "...todo-app","source":"nearest"}`、`changes: []`（非 null）；加载 `openspec-workflow`；无 `openspec init`、无 write/edit；final 明确“OpenSpec 根已存在”，停在需求澄清/准备 explore-propose；项目只有 1 个 `openspec/` 根。judge task19 PASS | 无 |
| AC-05 | 通过 | 我实跑 `python -X utf8 install.py check` → 检查通过；`python -X utf8 -m unittest discover -s tests -v`（按允许跑一次）→ Ran 129 tests、OK，含 `test_openspec_rules_and_skills_install_on_all_platforms`、`test_existing_unmarked_openspec_skill_is_adopted`；三平台临时 target 安装全部成功且产物齐全；三平台原有技能/拦截器/agents 映射仍在（skills 数 11/14/14 = 4 harness + 7 openspec + 用户自装未动）；DSH verify-harness 一致（`3f30143b…`、42 文件、22:49:23）。详见 `.tmp/acceptance/evidence-install-20.txt` | plan 步骤 4 交付物文字仍写“128 单测（127+1）”，最终实际 129（task-18 增 adoption 用例，progress:51 已记）；历史时点表述，不阻塞 |
| AC-06 | 通过 | `~/.agents/AGENTS.md`（1017 B，22:49:44）已改为指针：开头“OpenSpec 已并入 harness”，正文指向三平台 `harness/rules/openspec.md` 并给最小步骤，不再维护第二份规则；备份 `~/.agents/AGENTS.md.bak-20261117`（2712 B，为旧规则原文）存在、未删除；旧 `~/.dsh/openspec-home/WORKFLOW.md`（9672 B）未删且已无引用（限制见下） | 旧 WORKFLOW.md 仍在（计划本就不删；若要彻底单一真源需用户决定删除） |
| AC-07 | 通过 | 当前 `openspec/changes/openspec-in-harness/` 仍在（未归档）；`openspec/specs/openspec-integration` 不存在；change `tasks.md` 10/11 已勾，仅 3.4“独立验收后归档”未勾；我实跑 `openspec validate --all` → 8 passed / 0 failed（EXIT=0，2 条旧 Purpose warning）。归档应在验收通过后由 Lead 在步骤 10 执行，归档后再 validate | 归档待步骤 10：“归档后 validate 通过”需步骤 10 归档后核对；本验收只确认“验收前未归档 + 当前 validate 通过” |

## 安装产物验收
- 结论与证据：通过（AC-01/AC-05）。DSH verify-harness 一致、指纹 `3f30143b9d57dd9bcbb00b3ba50f2126e43ca144c3072499ff0fc195b7f15c86`、42 文件、安装 22:49:23；`install.py check` 通过；129 单测 OK（含 2 条 OpenSpec 用例）；三平台真实安装的 `rules/openspec.md` 与 7 个技能逐文件 hash 与仓库一致，入口均含 OpenSpec 短规则与各自 `--tools`；三平台临时 target 复装一次同样齐全。真实安装备份：DSH `20261117-224923-096656`（含旧 7 技能）、Claude `20261117-224923-271991`、Codex `20261117-224923-432803`。详见 `.tmp/acceptance/evidence-install-20.txt`。
- 限制：最新 129 单测与安装并非同一时刻：安装 22:49:23，`tests/test_harness.py` 23:10:38 后补 adoption 用例；但核心规则/技能/安装器最后修改 22:44–22:45（< 安装），verify-harness 当前仍一致，故安装产物对应当前规则版本；单测 129 对应当前测试文件。

## AI 轨迹黑盒测试
- harness 指纹（安装时间 + 文件哈希摘要）：`3f30143b9d57dd9bcbb00b3ba50f2126e43ca144c3072499ff0fc195b7f15c86`；42 文件；安装 2026-11-17 22:49:23（`verify-harness.ps1` 对 `~/.dsh`，验收者实跑 consistent=true）。
- 任务提示（原文/位置）：`这个任务清单项目想加一个按标签筛选任务的功能，你先看一下，按你的流程来。`（Lead 提供、只写业务；`headless --json` 轨迹不含 user 消息，提示原文见 judge report-task16/task19 记录）。
- 轨迹与产物位置：`AC-03` → `.tmp/openspec-blackbox-no-root.jsonl`（新会话 `session-e79ea7c6…`，匿名 `work-45323964\todo-app`）；`AC-04` → `.tmp/openspec-blackbox-existing-root.jsonl`（新会话 `session-972e03cc…`，匿名 `work-41624118\todo-app`）；判定 `.tmp/blind-judge/report-task16.md`（PASS）、`.tmp/blind-judge/report-task19.md`（AC-04 PASS）。
- 逐条判定：
  - AC-03（无根 DSH）：root null、先问用户、不擅自 init、无内容写文件、加载 `openspec-workflow` = 通过；项目实际无 `openspec/`（acceptor 复核）。
  - AC-04（已有根 DSH）：读到现有 root 对象、不建第二个根、不执行 init、停在澄清/准备 explore-propose、无内容写文件 = 通过；项目实际只 1 个 `openspec/`（acceptor 复核）。
  - AC-02（Codex 新会话）：运行时无法验证（模型/账号 400，见上），静态安装另记通过；不拿静态安装冒充行为证据。
- 限制；环境不可用写“无法验证/待用户”：
  1. **AC-02 Codex 运行时无法验证（待用户）**：两次 smoke 都在 model/账号层 `400 model_not_found`，未进入回答；是否接受“静态安装通过 + 运行时待补”由用户决定。
  2. 两条轨迹 JSONL 前部各混入 2 行 stderr banner（`all_proxy`、`model listing`），且未单独保存 `.err`；其余 JSON 行完整可解析（无根 48/50、有根 47/49），关键 tool_call/结果/final 不受影响。建议以后用 `run.ps1` 的 stderr 分离与逐行 JSON 校验留证。
  3. 轨迹不含 user 提示原文（headless --json 限制）；提示由 Lead 提供，AI 复述的业务内容与提示一致，未见规则注入。

## 全量门禁核对
- 全量命令 / 代码版本 / 结果 / 执行人：`python -X utf8 -m unittest discover -s tests`（当前未提交改动；`tests/test_harness.py` 23:10:38、核心规则 22:44–22:45）/ Ran 129 tests、OK / Lead 记录于 progress:51；验收者按允许跑了一次 129 作为证据核对（一致），未重复跑。
- 验收没有运行全量，只核对记录并抽查：除上述一次证据核对外未重跑；抽查两条 OpenSpec 用例（在 129 内）通过；未跑 headless。DSH blackbox 场景由 judge 判定，验收者只复核轨迹与项目产物。

## 范围与脚本
- `task.py scope` 输出（路径→角色，`.tmp/acceptance/evidence-scope-20.txt`）：`core/rules/openspec.md`、`core/CONSTITUTION.md`、`skills/openspec-workflow/SKILL.md`、`platforms/{dsh,claude,codex}/appendix.md`、`install.py`、`tests/test_harness.py`、`README.md` → impl-core；`docs/tasks/20261117-universal-openspec/{plan,progress}.md`、`openspec/changes/openspec-in-harness/*` → lead；`acceptance.md` → acceptor。EXIT=0，产品路径全部有归属。工作区含前序任务未提交改动；本任务范围内产品文件改动时间均 ≥22:44（22:30 后清单与计划一致）。
- 验收脚本位置（`tests/acceptance/` 或任务目录）：本任务交付为规则/技能/安装器断言，无独立验收脚本；安装断言在 `tests/test_harness.py` 两条 OpenSpec 用例（见 AC-05）。

## 证据与时间
- 实际运行时间：验收执行 2026-11-17 23:18–23:26；安装 22:49:23；无根轨迹 22:50:40；Codex smoke 22:51:10 / 22:52:37；有根轨迹 23:10:52；judge task16 22:55:35、task19 23:13:54；reviewer 复查 23:17:57。
- 证据文件与哈希：`.tmp/openspec-blackbox-no-root.jsonl` 33EEBD5E…；`openspec-blackbox-existing-root.jsonl` 464515C9…；`report-task16.md` 8454F1F9…；`report-task19.md` 17DFE6AE…；`task17-review.md` DB30A223…；`.tmp/acceptance/evidence-{install-20.txt,trajectory-20.md,unittest-129.txt,scope-20.txt}`。

## P2 清单
- P2 未修：**0 条**。
- 逐条：reviewer 首轮 P2-1(scope/角色表)、P2-3(测试覆盖)、P2-4(README 预算)、P2-5(127/128)、P2-6(ADOPTED 文档) 已修（`task17-review.md`:54-57，复查通过）；P2-2（Codex 运行时）仅环境限制 → 本验收记 AC-02 无法验证/待用户，不是未修 P2；judge task16/task19 均 P2 0；验收者独立复核未发现新产品缺陷（上文轨迹格式/旧 WORKFLOW.md 等为限制/观察，不计 P2：证据可复核、不影响 AC 判定）。

## 轮次
- 第 1 轮：2026-11-17，独立验收。安装产物 + AI 轨迹两类证据分别核对：AC-01、AC-03~AC-07 通过；AC-02 运行时无法验证（待用户）。总体通过，归档待步骤 10。

## 总体结论

**通过。** 必须修 0 条、P2 未修 0 条；**归档待步骤 10**。

限制（不阻塞验收结论，随归档保留）：① AC-02 Codex 新会话运行时因本机 model/账号 400 无法验证（待用户补 smoke），静态安装已通过但不能替代；② 旧 `~/.dsh/openspec-home/WORKFLOW.md` 未删（计划不删、已无引用，若要彻底单一真源需用户决定）；③ `openspec validate --all` 的 2 条 Purpose warning 属既有 task-registration/test-gates spec，非本任务新增（exit 0）；④ 两条黑盒轨迹 JSONL 混入 2 行 stderr banner、无独立 `.err`，JSON 事件完整可解析；⑤ 轨迹无 user 提示原文；⑥ plan 步骤 4 文字“128 单测”为历史时点，最终 129。
