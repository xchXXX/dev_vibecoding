# Tasks

## 1. 规格同步（先改）
- [x] 1.1 创建 OpenSpec 变更 `workflow-polish` 并写好提案、设计、任务清单与 4 份增量规格
- [x] 1.2 通过 `openspec validate workflow-polish --strict`

## 2. 工具门禁修复与测试（S2）
- [x] 2.1 在 `tests/test_workflow_simplification.py` 与 `tests/test_harness.py` 补齐端到端失败测试（`verdict_passed` 接入 `done`/`check` 与 `implemented` 核对“先改”文档）并确认失败
- [x] 2.2 在 `core/tools/task.py` 接通 `verdict_passed` / `verdict_text` 并恢复 `implemented` 时对“先改”文档的 `stale_docs` 检查
- [x] 2.3 更新 `evals/run.py` E12 名称与检查说明、`tests/test_harness.py` 对应注释

## 3. 规则、手册、模板与指南收敛（S3）
- [x] 3.1 更新 `core/CONSTITUTION.md`、`core/levels.md`、`core/rules/file-layout.md`（收紧不用方案边界、去“要分几批做”、单门禁内复查、收窄 `test-run` 与 `tiny` 粒度、`.tmp/<任务号>/` 删留清单；严守 170 行与 60 行预算）
- [x] 3.2 更新 `core/templates/{plan,plan-writing,progress}.md` 与 `skills/{gto,review}/SKILL.md`（单门禁内复查、不拆新步骤、先改文档不单设审核、去“各几轮/审查了几轮”、`tests/review/` 清理口径、常规步骤 3~6 步）
- [x] 3.3 更新 `evals/dsh-blackbox/README.md` 与清理 `openspec/specs/{task-registration,agent-roles}/spec.md` 头部旧描述
- [x] 3.4 跑通 `python install.py check` 与全部单元测试

## 4. 独立审查、黑盒复验与归档（S4–S6）
- [x] 4.1 独立 `reviewer` 完成全量代码、预算与全仓收敛审查（门禁内复查至 P2 清零）
- [x] 4.2 重装本地 DSH 并由独立 `acceptor` 完成干净新会话黑盒验证（含单步审验、先改文档不单设审核与极小改动陈述确认）
- [x] 4.3 归档 OpenSpec 变更 `workflow-polish`、三平台重装核对并登记 `done`
