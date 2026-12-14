# Tasks

## 1. 规格与核心红测试（前置阶段）
- [x] 1.1 新建任务 `docs/tasks/20261201-simplify-workflow-gates` 与 OpenSpec 变更 `simplify-workflow-gates`
- [x] 1.2 更新 `task-registration`、`agent-roles`、`review-loop`、`test-gates`、`ai-behavior-testing` 五份增量规格并跑通 `openspec validate`
- [x] 1.3 新增核心失败测试 `tests/test_workflow_simplification.py` 并确认当前在旧代码上失败

## 2. 工具与钩子（策略 B 彻底清理旧阶段）
- [x] 2.1 在 `core/tools/task.py` 移除 `docs`、`tests`、`batch` 阶段分支与真正死代码（`docs_review_*`、`reviewed_snapshot`、`first_docs`、`has_first_docs`、`parse_reviewed`、`REVIEWED`、旧 `fingerprint(root, rel)` 文档指纹辅助函数），开放 `approved -> implemented`；保留并调整 `RESULT_STAGES`、`EDITABLE`、`STATUS`、`allowed_next`、`register`、`next_step_hint`；取消 `regular` 拆 `impl-*` 强制要求并给 GTO 加“至少一个 impl-*”门禁；核对 `docs/tasks/` 历史目录不阻塞扫描
- [x] 2.2 在 `platforms/claude/hooks/done_check.py` 移除 `docs`、`tests`、`batch` 阶段及 `WANTED_AGENT["docs"]`

## 3. 规则、模板、手册与平台同步收敛
- [x] 3.1 更新 `core/CONSTITUTION.md`、`core/levels.md`、`core/glossary.md`，写入“4 类测试白名单、其余默认不写”与谁实现谁自测口径，保持常驻文件合计 <= 170 行
- [x] 3.2 更新 `core/templates/{plan,plan-writing,progress}.md` 及 `flows/{regular,gto}.md`；`acceptance.md` 核对后只做条件说明的小调整（scope 输出改为“有角色表时”）
- [x] 3.3 更新 `skills/gto`、`skills/review`；`skills/bugfix` 核对后不用改（没有旧阶段表述）
- [x] 3.4 更新 `platforms/{claude,codex,dsh}/appendix.md`、`platforms/claude/agents/reviewer.md` 与 `README.md`

## 4. 清理历史过期测试与评测（全仓无残留）
- [x] 4.1 删除 `tests/test_harness.py` 中直接绑定 `docs`/`tests`/`batch` 门禁的过时用例（约 10 条：`test_gto_docs_review_before_tests`、`test_gto_reapproval_keeps_docs_review_when_docs_unchanged`、`test_gto_docs_content_change_needs_rereview`、`test_gto_docs_changed_after_review_can_be_reviewed_again`、`test_gto_without_first_docs_skips_docs_review`、`test_gto_batches`、`test_regular_batches`、`test_docs_review_needs_reviewer` 等）
- [x] 4.2 更新 `tests/test_harness.py` 中涉及流转和提示语的用例（约 8~10 条：`test_usage_docs_checked_at_implemented`、`test_gto_usage_docs_checked_at_implemented`、`test_full_order_enforced`、`test_edit_allowed_and_hints`、`test_only_editable_stages_allow`、`test_level_locked_after_approval`、`test_plan_ready_allowed_mid_construction`、`test_role_table_rules` 等）以及 `tests/review/test_ddd_gate_review.py`
- [x] 4.3 更新 `evals/run.py`（`full_flow_checks`、`e7_checks`、`e12_checks` / `doc_edited_before_tests`）与 `evals/dsh-blackbox/`（`README.md`、`setup.ps1`、`run.ps1`、`regular` 场景与提示词）

## 5. 验证、审查、黑盒验收与归档
- [x] 5.1 运行 `python install.py check` 与 `python -m unittest discover -s tests` 全部通过（project-ops 自带测试受 Windows 符号链接权限限制，见 progress）
- [x] 5.2 独立 `reviewer` 完成全仓代码、170 行预算与无过期收敛审查（P2 清零）
- [x] 5.3 重装本地 DSH 并由独立 `acceptor` 完成新会话无提示黑盒验收
- [x] 5.4 归档 OpenSpec 变更 `simplify-workflow-gates`、完成三平台重装核对并登记 `done`
