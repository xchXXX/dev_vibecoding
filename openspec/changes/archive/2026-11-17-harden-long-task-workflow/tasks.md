# Tasks

> 施工前先确认与 `add-ddd-workflow` 的先后顺序；两者都改 `task.py`、`templates/plan.md`、`templates/plan-writing.md`、`levels.md`，后做的必须 rebase，不能覆盖对方改动。
>
> 进度口径：1.x–4.2、5.1–5.2 已在实现和 Lead 门禁阶段完成；5.3–5.5 属于 Lead 的步骤 9 和独立验收，尚未执行，保持未勾；`agent-roles` 验收项里“done 后继续”改为在 `levels.md` 和 `progress.md` 核对（`bugfix` 不在本变更的文档清单内）。

## 1. 先改定义行为的规则文档

这些文件本身就是本次改动的行为定义，必须先改成“改完后应该是什么样”，后面的测试和实现以它们为准。

- [x] 1.1 `core/CONSTITUTION.md`：在“等待与子代理”一节加一句“多批或返工的任务，审查者/验收者从头用到尾，返工只发本轮问题和改动范围”。验证：`python install.py check` 通过，守则+任务分级不超过 170 行。
- [x] 1.2 `core/levels.md`：阶段表补 regular 的 batch 用法；写明“batch 是登记节点，GTO 是分工方法”；补“同命令同版本只跑一次”“全量门禁点”“done 后新建 tiny/regular 任务”；GTO 建议措辞从“可以建议”改为“默认建议”。验证：`install.py check` 通过，合计仍 ≤170 行。
- [x] 1.3 `core/templates/plan.md`：施工流程下加“本次角色与写范围”表；验收点下加“期望看到写数值/边界/反例”；复测约定处留全量门禁点位置。验证：`task.py new` 生成的方案能看到角色表。
- [x] 1.4 `core/templates/plan-writing.md`：写明角色命名（职责-对象）、角色表与步骤“谁做”、验收点写数值/边界/反例、跨文件计数从单一真源、契约冻结、全量门禁点。验证：`install.py check` 通过。
- [x] 1.5 `core/templates/progress.md`：加派发记录、审查者身份、测试命令/版本/结果、全量门禁证据、冻结 P2、用户决定、后续任务记录位。验证：`install.py check` 通过。
- [x] 1.6 `core/templates/flows/regular.md`：流程图标出“分了批时每批审查通过登记 batch 再进下一批”。验证：`task.py new` 生成的常规方案里有 batch 说明。
- [x] 1.7 `skills/gto/SKILL.md`：加“固定角色”小节（lead/实现/前端/审查/验收职责与写范围、返工回原实现者、Lead 不代做实现、名称=角色编号、派发记录、scope 核对）；补每批门禁、全量门禁点、契约冻结、测试归属。验证：`install.py check` 通过，手册 ≤150 行。
- [x] 1.8 `skills/review/SKILL.md`：改“问题怎么写”（必须修带失败测试、测试归属、实现者不得改）；加复审轮不新增阻塞项、P2 冻结、增量复验包、审查者/验收者复用、验收按 AC 不重跑全量、四类回改分流。验证：`install.py check` 通过，手册 ≤150 行。
- [x] 1.9 `platforms/dsh/appendix.md`：把“子代理”改成“持久角色”：spawn_teammate/send_message 映射、inactive 语义、不能扇出、任务板只是提示、隔夜重建交接包、名称=角色编号、无 hook 自查（status/check/scope）。验证：`install.py check` 通过。
- [x] 1.10 `platforms/claude/appendix.md`：reviewer 只读时测试全文由 Lead 原样保存、acceptor 执行；同一审查者/验收者用 SendMessage 续聊；全量证据由主协调者跑、验收核对。验证：`install.py check` 通过。
- [x] 1.11 `platforms/codex/appendix.md`：子代理优先续聊原代理，拿不到就交接换人并写原因；名称规则同核心。验证：`install.py check` 通过。

## 2. 测试先行（task.py）

- [x] 2.1 在 `tests/test_harness.py` 加 regular batch 用例：review:pass→batch→implemented→review→acceptance 通过；没登记 batch 就登记下一批 implemented 被拒；单批 regular 不受影响；GTO batch 不变。验证：`python -m unittest tests.test_harness -k batch` 新用例如期失败。
- [x] 2.2 加角色表用例：GTO 缺角色表拒绝；regular 无角色表放行；非法名/重复/空写范围拒绝；步骤 owner 未登记拒绝；合法角色表通过。验证：新用例如期失败。
- [x] 2.3 加 `scope` 用例：路径命中角色、路径未归属、任务无角色表三种情况。验证：新用例如期失败。

## 3. 实现 task.py

- [x] 3.1 `allowed_next` 给 regular 的 `review:pass` 加 `batch`；去掉 `batch` 的 GTO 限制；更新 `next_step_hint`。验证：2.1 用例通过，原有测试通过。
- [x] 3.2 解析“本次角色与写范围”表；实现角色编号/重复/写范围/步骤 owner 校验；GTO 缺表拒绝、regular 放行。验证：2.2 用例通过，原有测试通过。
- [x] 3.3 新增 `scope` 子命令（目录前缀/文件精确匹配，未归属非零退出，无角色表提示）。验证：2.3 用例通过。
- [x] 3.4 适配 `tests/test_harness.py` 里受影响的 helper（`fill_plan` 等）和原有用例；保证原有行为测试不减少。验证：`python -m unittest discover -s tests` 全过。

## 4. 对账与实现后文档

- [x] 4.1 按最终实现核对规则文本与 `task.py` 行为一致；发现不符先改规则文档，再改实现。
- [x] 4.2 `README.md` 的“能管住什么、管不住什么”补：regular batch、角色表/scope、测试不重复跑、全量门禁点、done 后新任务；DSH 无 hook 的限制写清。验证：`install.py check` 通过。

## 5. 整体验证

- [x] 5.1 `python install.py check` 通过（篇幅、日期、引用、预算）。
- [x] 5.2 `python -m unittest discover -s tests` 全过。
- [x] 5.3 受影响模拟考：已执行 13 题，但 Claude OAuth 会话过期，13 题全部“助手没跑起来、无法验证”，证据 `.tmp/evals/results-20261117-044250.md`；按方案注明“模拟考无法验证”，不冒充通过。
- [x] 5.4 在 `.tmp/accept-project` 由独立验收者演练：regular 多批登记 batch、GTO 缺角色表被拒/补齐通过、`scope` 越界；日志 `.tmp/accept/ac01-ac03.log`。
- [x] 5.5 安装演练：独立验收者在 `.tmp/accept-dsh` 做真实 dsh 安装并核对 AGENTS.md 与技能清单；真实 `~/.dsh` 未安装，留给用户确认。

## Workflow follow-up

- [x] 独立审查、独立验收通过后，`openspec archive harden-long-task-workflow`，把行为并进 `openspec/specs/`；归档后确认四个能力的 spec 内容完整、Purpose 不是占位符。
- [x] 与 `add-ddd-workflow` 的冲突处理结果写入两边任务记录，避免下次重复踩坑：本任务先做，add-ddd-workflow 后续 rebase 本任务对 `task.py`、`plan.md`、`plan-writing.md`、`levels.md` 的改动。
