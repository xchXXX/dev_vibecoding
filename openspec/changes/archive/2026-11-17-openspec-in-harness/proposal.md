# Proposal

## Why

OpenSpec 现在只在 DSH 侧生效：触发规则在用户级 `C:\Users\Laptop\.agents\AGENTS.md`，`openspec-*` 技能和 `openspec-home/WORKFLOW.md` 只在 `~/.dsh` 下；harness 安装器不复制这些内容。结果换到 Codex/Claude 或新项目时，OpenSpec 规则和技能不会默认加载，同一个“通用规则”在不同平台表现不一致。

用户要求：OpenSpec 应该是**所有平台、所有项目**都默认遵守的通用规则，不是 DSH 专属。

## What Changes

- 把 OpenSpec 触发规则并入 harness 共享层：`core/CONSTITUTION.md` 加一条简短触发 + 按需读取入口，详细流程放 `core/rules/openspec.md`。
- 把 7 个 `openspec-*` 技能放进 harness `skills/`，让 `install.py` 随所有平台一起安装；`openspec-workflow` 去掉 DSH 私有路径，改为引用 harness 规则和全局 `openspec` 命令。
- 平台附录补各自初始化工具名：DSH `--tools dsh`、Claude `--tools claude`、Codex `--tools codex`；项目根没有 OpenSpec 时先问用户，不擅自 init。
- 处理旧全局规则 `~/.agents/AGENTS.md`：改为指向 harness 版本，避免两份规则各自演化；不删除用户文件，但不再作为唯一真源。
- 验收后归档；`tasks.md` 全勾、独立审查/黑盒验收通过才允许归档。

## Impact

- 受影响：`core/CONSTITUTION.md`、新增 `core/rules/openspec.md`、`skills/openspec-*`、三平台 appendix、`install.py` 的检查/安装测试、README。
- 所有已安装平台重新安装后生效；项目不初始化 OpenSpec 时按规则询问用户，不强制创建。
- 不改变 OpenSpec CLI 本身；不删除已有 `openspec/` 变更；不提交/推送。
