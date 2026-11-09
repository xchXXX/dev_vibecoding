# 旧版（v1）归档

这里是 harness 第一版的全部内容，只读保留，供查证和恢复旧任务用。新版不再引用这里的任何文件。

需要用旧版做完某个在途任务时：切到 `main` 分支（或 `archive/v1` 里的对应文件），旧版仍然完整可用。

## 旧内容去哪了

| 旧版 | 新版对应 | 处理 |
|---|---|---|
| `templates/codex/AGENTS.global.md`（全局入口） | `core/CONSTITUTION.md` + `platforms/*/appendix.md` | 重写 |
| `rules/items/`（29 条规则） | `core/rules/`（3 条）+ 守则 + 手册 | 精简合并，见下表 |
| `skills/global-task-orchestrator/`（GTO） | `skills/gto/` + `core/tools/task.py` | 重写为三份文件 + 阶段登记 + 审查/验收循环 |
| `skills/gto-standalone/` | — | 删除（GTO 的整包副本） |
| `skills/fix-closure-gate/` | `skills/bugfix/` | 保留核心：复现 → 原因 → 命中证明 → 回归 |
| `skills/command-failure-memory/` | 守则一句话 + 项目 `docs/known-issues.md` | 去掉数据库 |
| `skills/pre-dev-benchmark/` | `archive/v1/skills/pre-dev-benchmark/` | 归档；做 agent 评测时可参考 |
| `~/.codex/skills/project-ops`（只装在本机） | `skills/project-ops/` | 原样收编，只改引用路径 |
| `modules/tooling/task_workspace.py` 等普通任务工具 | — | 去掉（普通任务不再需要 task.json） |
| `docs/ai/`、`docs/tasks/`、`docs/plans/` | `archive/v1/docs/` | 历史任务记录 |
| 规则索引、路由校验、发布同步、bootstrap/sync/doctor 脚本 | `install.py` | 去掉，由一个安装器代替 |
| `scripts/project-env-doctor.py`、`provision-wsl.py`、`resolve-wsl-path.py`、`runtime_common.py`、`config/ai/wsl-tool-baseline.json` | `platforms/codex/wsl-env/` | 原样保留，随 Codex 安装 |
| `tests/harness/`（GTO 门禁测试） | `tests/test_harness.py` + `evals/` | 改测行为而不是门禁 |
| LangGraph 教程、论文讲稿等 | `archive/v1/docs/` | 与 harness 无关，留给你决定去留 |

## 29 条规则的去向

| 规则 | 去向 |
|---|---|
| 说明默认使用中文、用户提问先回答再继续、落盘前先给简短计划、变更约束、提交与验证、测试临时文件必须清理、子代理慢任务不得干预 | 守则 |
| 修复闭环闸门、关键前提先验证 | 守则 + `bugfix` 手册 |
| 分支与发布管理 | `core/rules/git-and-release.md` |
| 通用文件存储位置、文件存储位置强制约束 | 合并为 `core/rules/file-layout.md` |
| 容器构建与增量交付 | `core/rules/container-delivery.md` |
| 命令构造约束、脚本运行基线、缺失工具分层、窗口附件路径桥接、平台噪音判定 | `platforms/codex/appendix.md`（去掉了 CFM 闭环和迁移维护标志这类实施状态） |
| 仓库目录边界、真源入口 | 属于项目私有，回到各项目自己的 `AGENTS.md` |
| 审阅返工固定路由、复杂任务全局编排、子代理委派与协作、长任务实施顺序 | `core/levels.md`（统一流程）、`skills/review`、`skills/gto` |
| 核心文档与测试先于代码实现、文档分流与实现前闸门、方案与施工文档必填字段 | 并入统一流程和方案模板；必填章节由阶段登记工具检查 |
