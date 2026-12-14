# Spec Delta

## MODIFIED Requirements

### Requirement: 黑盒测试使用被测 Agent 的真实入口

涉及 AI 行为的任务 SHALL 在方案中说明被测 Agent、其正常入口、互动场景、要观察的结果和证据。被测对象是本 harness 时，SHALL 在全新 DSH 会话中使用真实编程任务进行测试，并在开测前安装和核对当前 harness；通过 CLI 跑黑盒时 SHALL 优先由独立 `acceptor` 直接调用官方 CLI 逐轮互动，仅当平台权限或环境阻断子代理调用时才降级为由 `lead` 按 `acceptor` 给出或规定的提示原文原样代发并把完整原始轨迹交回 `acceptor` 判定。被测对象属于其他项目时，SHALL 从该项目自身的正常产品入口按该项目和任务实际内容测试，SHALL NOT 要求使用 DSH。测试场景 SHALL 聚焦本次行为，不得强制套用分批或无关的 GTO 场景。

#### Scenario: 测试 harness 自身

- **WHEN** 本次改动影响 harness 如何指导开发助手
- **THEN** 优先由独立验收代理在最新安装指纹对应的全新 DSH 会话中以编程任务进行无提示黑盒测试

#### Scenario: 测试其他项目的 Agent

- **WHEN** 本次改动影响业务项目里的 Agent
- **THEN** 验收代理从该项目自己的正常入口开始新会话，不使用 DSH 代替目标产品

#### Scenario: 最小场景覆盖本次变化

- **WHEN** 方案为 AI 行为改变设计黑盒测试
- **THEN** 它选取能验证本次改变的最小真实任务，不为了流程形式增加无关的分批或 GTO 场景
