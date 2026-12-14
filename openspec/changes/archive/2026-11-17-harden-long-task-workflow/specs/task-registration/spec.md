# Spec Delta

## Purpose

让 regular 多批任务有批次登记节点，并让角色表、步骤归属、改动路径归属可以被登记工具检查。

## ADDED Requirements

### Requirement: regular 任务可以登记批次

`task.py` SHALL 允许 regular 任务在审查通过后登记 `batch`（开始下一批），随后登记 `implemented`、`review`，行为与 GTO 的 batch 一致；未登记 batch 时 SHALL 不能继续下一批。GTO 的现有 batch 行为 SHALL 不变。

#### Scenario: regular 分批

- **WHEN** regular 任务第一批审查通过，助手登记 `batch "开始第 2 批"`
- **THEN** 登记成功，之后可以继续登记 `implemented` 和 `review`

#### Scenario: 没登记 batch 就做下一批

- **WHEN** regular 任务审查通过后，没有登记 `batch`，直接登记第二批的 `implemented`
- **THEN** 登记被拒绝，提示先登记 `batch` 开始下一批

#### Scenario: 单批 regular 任务

- **WHEN** regular 任务只有一批，审查通过后直接登记 `acceptance`
- **THEN** 行为与改动前一致，不要求 batch

#### Scenario: GTO batch 不变

- **WHEN** GTO 任务按原有流程登记 `batch`
- **THEN** 行为与改动前一致

### Requirement: 方案角色表校验

`task.py` SHALL 在登记 `plan-ready` 和 `check` 时校验“本次角色与写范围”表（如果存在）：角色编号为小写连字符格式、不重复、不在黑名单（`agent`、`helper`、`worker`、`subagent`、`a`、`b`、`c` 等）、写范围非空；步骤表“谁做”只能使用角色表里的编号或 `lead`。GTO 任务 SHALL 必须有角色表；regular 任务没有角色表时 SHOULD 不报错。

#### Scenario: GTO 缺角色表

- **WHEN** GTO 任务方案没有“本次角色与写范围”表，登记 `plan-ready`
- **THEN** 登记被拒绝并提示补表

#### Scenario: 非法角色编号

- **WHEN** 角色表出现 `agent1` 或 `子代理-a`
- **THEN** 登记被拒绝，提示用“职责-对象”的小写连字符格式

#### Scenario: 重复或空写范围

- **WHEN** 角色表里角色编号重复，或某个角色写范围为空
- **THEN** 登记被拒绝并指出具体行

#### Scenario: 步骤角色未登记

- **WHEN** 步骤表“谁做”写了一个不在角色表里的编号
- **THEN** 登记被拒绝，指出步骤和未知编号

#### Scenario: regular 没有角色表

- **WHEN** regular 任务没有角色表，其余章节完整
- **THEN** 登记 `plan-ready` 按原规则通过

### Requirement: scope 归属核对命令

`task.py scope <任务目录> <路径...>` SHALL 按角色表的写范围输出每个路径的归属角色；路径不属于任何角色或任务没有角色表时 SHALL 给出明确提示并非零退出。写范围支持目录前缀和文件精确匹配。

#### Scenario: 路径属于某角色

- **WHEN** `impl-backend` 的写范围是 `modules/sfe-core/`，执行 `task.py scope <任务目录> modules/sfe-core/domain/x.py`
- **THEN** 输出该路径属于 `impl-backend`，退出码 0

#### Scenario: 路径越界

- **WHEN** 路径不属于任何角色的写范围
- **THEN** 输出未归属并给出可能原因（写范围没覆盖、任务没登记角色），退出码非 0

#### Scenario: 没有角色表

- **WHEN** 任务没有角色表，执行 `task.py scope`
- **THEN** 提示先补角色表，不以“全部通过”退出
