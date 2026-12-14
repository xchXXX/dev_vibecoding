# openspec-integration Specification

## Purpose
让 OpenSpec 的触发规则、工作流和技能成为 harness 的一部分，所有平台安装后都在新会话默认加载；所有项目按同一规则判断是否需要 OpenSpec，避免只有 DSH 遵守。

## Requirements

### Requirement: 所有平台默认加载 OpenSpec 触发规则

安装 harness 的 Claude、Codex、DSH、Antigravity 新会话 SHALL 在自己的全局入口中包含 OpenSpec 触发规则和 `rules/openspec.md` 入口。

#### Scenario: Codex 新会话

- **WHEN** 用户在任意项目新开 Codex 会话并要求新增功能
- **THEN** Codex 先判断 OpenSpec 根；root 为 null 时询问用户是否初始化，不擅自创建；有 root 时先走 explore/propose

#### Scenario: DSH 新会话

- **WHEN** 用户在任意项目新开 DSH 会话并要求新增功能
- **THEN** DSH 同样先判断 root 并按要求走 OpenSpec

#### Scenario: Antigravity 新会话

- **WHEN** 用户在任意项目新开 Antigravity 会话并要求新增功能
- **THEN** Antigravity 从全局 `AGENTS.md` 加载 OpenSpec 触发规则并在附录中获得 `openspec init --tools antigravity` 指引，先判断 root、不擅自创建

### Requirement: OpenSpec 技能随 harness 安装

四个平台安装后 SHALL 在各自 `skills/` 下拥有 `openspec-workflow`、`openspec-explore`、`openspec-propose`、`openspec-apply-change`、`openspec-archive-change`、`openspec-sync-specs`、`openspec-update-change`。

#### Scenario: 安装后核对

- **WHEN** 用临时 target 安装 Claude/Codex/DSH/Antigravity
- **THEN** 每个安装的 skills 目录都包含上述 7 个目录，`openspec-workflow` 引用 harness 规则而不是 DSH 私有路径

### Requirement: 不改 OpenSpec 行为

OpenSpec CLI 与项目既有 `openspec/` 变更的行为 SHALL NOT 被改变；助手 SHALL NOT 自动初始化项目，SHALL NOT 删除或重建已有变更根；归档 SHALL 只在独立验收通过后执行。

#### Scenario: 项目没有 OpenSpec

- **WHEN** 项目 `openspec list --json` 的 root 为 null
- **THEN** 助手先问用户是否初始化，用户明确不用时按豁免继续；不自动创建 `openspec/`

#### Scenario: 已有 OpenSpec

- **WHEN** 项目已有 `openspec/` 和进行中的变更
- **THEN** 助手读取现有 root，按现有变更流程继续，不新建第二个根
