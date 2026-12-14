# Design: 收尾修复工作流门禁与单轮审验措辞

## Context

`core/tools/task.py` 已定义 `verdict_text()` 和 `verdict_passed()`，但未在 `register("done")`、`awaiting-user` 和 `cmd_check` 中调用；`register("implemented")` 仅核对 `"实现后"` 文档。`core/CONSTITUTION.md`（77 行）与 `core/levels.md`（91 行）合计 168 行，距 `install.py` 的 170 行预算只剩 2 行余量。

## Goals / Non-Goals

- **Goals**:
  - 端到端修通验收结论兼容与“先改”文档核对。
  - 保持 `CONSTITUTION.md` + `levels.md` ≤ 170 行，`file-layout.md` ≤ 60 行。
  - 消除模型把门禁内复查误解成拆多轮审查/验收步骤的文本歧义。
  - 从规则源头上遏制 `test-run` 流水账膨胀、`.tmp/` 混放与 `tiny` 过度验证。
- **Non-Goals**:
  - 不恢复 `docs`、`tests`、`batch` 旧阶段或 `test-writer`。
  - 不增加程序自动清理 `.tmp/` 的强制拦截逻辑（交由 `lead` 在审验全部通过后、`done` 前按明确二选一清单执行）。

## Decisions

1. **验收结论兼容与“先改”文档核对**：`register("done")` 和 `cmd_check` 改用 `not verdict_passed(results.get(ac))`，`awaiting-user` 改用 `any(verdict_text(v) == "待用户" ...)`；`register("implemented")` 对 `("先改", "实现后")` 依次检查 `stale_docs`。
2. **极小改动免建档边界**：用户明确说“不用方案”并当场授权的一行文案/配置改动，可免建任务记录与 `plan.md`，但动手前仍须向用户简短陈述改哪处、改前/改后和怎么验证并经确认。
3. **单一审验门禁措辞**：全任务步骤表只建 1 个审查步骤和 1 个验收步骤；复查/复验是门禁内部动作，不得另建步骤；先改文档改完直接进施工，不单设文档审核。
4. **`test-run` 与 `.tmp/<任务号>/` 口径**：`test-run` 只用于多代理需要复用结果的正式回归或全量门禁，排除 `.tmp/` 探针、语法/OpenSpec 校验、构建打包及单人局部试跑；`.tmp/<任务号>/` 收尾由 `lead` 在审验全部通过后、`done` 前只删一次性探测/调试脚本和临时项目副本/空目录，日志/快照/包/媒体/环境保留并在汇报列路径。
