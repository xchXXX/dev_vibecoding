# Design: 精简开发测试门禁与长任务流程

## Context

`task.py` 已内置步骤依赖 DAG（`steps ready` / `steps start` / `steps complete`）以及写范围归属检查（`scope`），能够在不切人工批次的前提下处理“无依赖并行、有依赖串行”。同时 `done_check.py` 的 `test_problem` 原本就只核对“改代码后是否跑过已有测试”，并不强迫必须新写测试。旧规则之所以慢，主要来自强制 `docs` 预审、`tests` 前置失败、`test-writer` 全量铺测与 `batch` 中途审查停顿。

## Goals / Non-Goals

- **Goals**:
  - 严格保留“任何改动前先给方案、等用户批准”的防线。
  - 彻底清理 `docs`、`tests`、`batch` 阶段名、流转判断及死代码（策略 B），防止双轨残留。
  - 将写测试收敛到 4 类高价值白名单、每类 1~3 个快测试，降低日常验证开销。
  - 保持 `core/CONSTITUTION.md` 与 `core/levels.md` 总行数 <= 170 行的硬预算。
- **Non-Goals**:
  - 不取消独立 `reviewer` 与独立 `acceptor` 最终一次把关。
  - 不取消 `done_check.py`“改了代码后必须跑已有受影响测试”的防回归底线。
  - 不修改 `archive/` 只读历史及无关进行中变更 `add-ddd-workflow`。

## Decisions

1. **阶段流转（策略 B）**：`EDITABLE = {"approved", "implemented", "review:fail", "acceptance:fail"}`；`RESULT_STAGES = ("review", "acceptance")`；`allowed_next` 从 `approved` 直接允许 `{"implemented", "plan-ready", "paused"}`；统一在 `implemented` 时核对“实现后”文档（`先改` 文档仍在 `implemented` 前或随实现前由主协调者完成，不再卡单独的 `docs` / `tests` 阶段）。
2. **角色与归属**：`regular`（含返工）一律允许由主助手完成，不强制角色表和 `impl-*`；`gto` 强制填写角色表（不含 `test-writer`），并把模块测试路径划入对应 `impl-*` 写范围（多端并行需要接口桩时可划给 `lead`）。
3. **测试收敛与黑盒同步**：`tests/test_harness.py` 删除直接测试 `docs`/`tests`/`batch` 门禁的过时用例，改写流转与提示语断言；`evals/run.py` 与 `evals/dsh-blackbox/` 同步移除 `tests` 阶段、`test-writer` 与 `regular-batches` 分批要求。

## Risks / Trade-offs

- **删除旧阶段对老任务目录的影响**：历史目录中如有未达 `done` 的陈旧草稿可能触发未知阶段提示；实施时核查 `docs/tasks/` 确保不会阻塞当前任务扫描。
- **减少测试数量可能漏测边界**：通过“4 类白名单 + `reviewer` 补失败测试 + `acceptor` 黑盒验收”三道互补控制风险。
