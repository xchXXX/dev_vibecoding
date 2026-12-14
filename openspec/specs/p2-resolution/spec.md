# p2-resolution Specification

## Purpose
取消 P2 冻结遗留：所有 P2 事项必须在本任务修复；done 前清零，P2 过大只能由用户明确决定另立新任务。

## Requirements

### Requirement: P2 必须修复

审查者 SHALL 继续区分必须修与 P2，但 P2 SHALL 在本任务内修复，不得冻结后遗留。`review pass` 可以按批次通过，但任务 `done` 前所有 P2 SHALL 为已修复或由用户明确移入新任务。P2 SHALL 包括主协调者/Lead 自己发现或造成的问题，不得因角色是主协调者而豁免。

#### Scenario: 审查发现 P2

- **WHEN** 审查报告列出 P2，包括主协调者/Lead 自己发现或造成的问题
- **THEN** P2 记入 `progress.md` 清单，由原实现者在本任务修复；修完由原审查者复查；主协调者不能以“这是我自己写的/我协调的”为由跳过

#### Scenario: review pass 但仍有 P2

- **WHEN** 审查通过但 P2 清单未清零
- **THEN** 可以继续下一批或进入验收准备，但不能登记 `done`，直到 P2 全部修复

#### Scenario: 验收发现新 P2

- **WHEN** 独立验收发现新的 P2
- **THEN** 同样交回原实现者修复，清零后再验收

### Requirement: P2 过大时由用户决定新任务

P2 需要新的方案范围、跨任务或用户不希望本任务扩大时，主协调者 SHALL 停下来向用户说明选项；只有用户明确同意另立任务，才能在 `progress.md` 记录新任务号并把该 P2 移出本任务。审查者或主协调者 SHALL NOT 自行冻结或静默遗留。

#### Scenario: P2 超出范围

- **WHEN** 某条 P2 需要新的方案或独立任务
- **THEN** 主协调者向用户报告选项和建议，等待用户决定；用户同意后才记录新任务号

#### Scenario: 用户不同意另立

- **WHEN** 用户要求在本任务修
- **THEN** 在本任务修复并复查，不能以“已冻结”收口

### Requirement: done 前 P2 清零

任务 `done` 前 SHALL 核对 `progress.md` 的 P2 清单：每条要么已修复并有复查结论，要么有用户明确同意的新任务号和记录；存在未处理 P2 SHALL NOT 登记 done。验收者 SHALL 在 `acceptance.md` 写“P2 未修 0 条”。

#### Scenario: P2 未清零登记 done

- **WHEN** `progress.md` 还有未修 P2，助手登记 `done`
- **THEN** 登记被拒绝或验收不通过，提示先修完 P2 或由用户移入新任务

#### Scenario: P2 清零

- **WHEN** 所有 P2 已修复或已由用户移入新任务
- **THEN** 验收记录写“P2 未修 0 条”，可以登记 done
