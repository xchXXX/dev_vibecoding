# openspec-integration Specification Delta

## MODIFIED Requirements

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
