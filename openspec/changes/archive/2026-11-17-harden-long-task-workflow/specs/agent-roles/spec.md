# Spec Delta

## Purpose

让多批、多轮的长任务有固定角色、语义化命名和可核对的归属，避免 Lead 代做实现、子代理名称混乱、任务派错人。

## ADDED Requirements

### Requirement: 多批或多轮任务使用固定角色并复用

方案里分了多个批次，或同一角色会发生多轮返工/复查时，任务 SHALL 为每个角色只创建一次代理，后续批次和复查通过续聊继续使用同一个代理；单批单轮任务 MAY 使用一次性子代理。

#### Scenario: 多批任务复用同一审查者

- **WHEN** 方案分了多批，第一批审查开始时创建了审查者
- **THEN** 后续批次的审查和复查交回这个审查者，不新建新的审查者；`progress.md` 记录审查者身份和每轮复查范围

#### Scenario: 单批单轮允许一次性

- **WHEN** 任务只有一个批次、审查也只需要一轮
- **THEN** 允许使用一次性子代理，不要求建持久角色

#### Scenario: 原代理不可用

- **WHEN** 原审查者或实现者被停掉、平台线程不足、会话断开，或上下文过长无法继续
- **THEN** 按交接包换人：交接包包含方案摘要、已通过结论、上一轮问题清单、`git diff` 范围；`progress.md` 写明换人原因

### Requirement: 子代理名称反映实际工作

子代理名称 SHALL 采用“职责-对象”的小写连字符格式，能看出它在这单任务里做什么；名称 SHALL 与方案角色表的编号一致。禁止使用 `agent1`、`a`、`helper`、`worker`、`子代理 A/B` 等无法看出工作的名称。

#### Scenario: 合法名称

- **WHEN** 方案角色表定义 `impl-backend`、`impl-web-board`、`reviewer`
- **THEN** 实际创建的代理使用这些编号作为名称，方案、消息、任务板、`progress.md` 都只引用这些编号

#### Scenario: 非法名称

- **WHEN** 方案角色表里出现 `agent1`、`helper`、`子代理-a` 这类名称
- **THEN** 登记 `plan-ready` 被拒绝，提示改为“职责-对象”格式

#### Scenario: 换人保留角色编号

- **WHEN** `impl-backend` 不可用，换成第二个实现代理
- **THEN** 新代理名为 `impl-backend-2`，角色编号 `impl-backend` 不变；`progress.md` 记录映射和原因

### Requirement: 方案角色表与步骤归属

方案的“施工流程”节 SHALL 包含“本次角色与写范围”表，列为角色编号、做什么、写范围；GTO 任务必须填写，regular 任务可选。步骤表的“谁做”列 SHALL 只使用角色表中的编号或 `lead`。

#### Scenario: GTO 缺少角色表

- **WHEN** GTO 任务的方案没有角色表，助手登记 `plan-ready`
- **THEN** 登记被拒绝，提示补“本次角色与写范围”表

#### Scenario: regular 不写角色表

- **WHEN** regular 任务没有角色表，其余章节完整
- **THEN** 登记 `plan-ready` 按原规则通过，不因缺角色表被拒

#### Scenario: 步骤 owner 未登记

- **WHEN** 角色表只有 `impl-backend` 和 `reviewer`，步骤表“谁做”出现 `impl-web`
- **THEN** 登记被拒绝，指出该步骤的角色编号不在角色表内

### Requirement: 派发记录与写范围核对

`progress.md` SHALL 记录每次派发：批次、角色编号、任务、写范围、前置条件、结果。`task.py scope <任务目录> <路径...>` SHALL 按角色表写范围核对改动路径归属，输出每个路径属于哪个角色；路径不属于任何角色或任务没有角色表时给出明确提示。

#### Scenario: 派发记录完整

- **WHEN** 主协调者把批次二的实现任务派给 `impl-backend`
- **THEN** `progress.md` 出现一条派发记录，含批次、角色、任务、写范围、前置条件和结果

#### Scenario: 改动路径越界

- **WHEN** `impl-backend` 的写范围是 `modules/sfe-core/`，批次收口时对 `modules/web/src/board.tsx` 执行 `task.py scope`
- **THEN** 命令指出该路径属于前端角色（或不在任何角色写范围内），不静默通过

#### Scenario: 任务没有角色表

- **WHEN** 任务没有“本次角色与写范围”表，助手执行 `task.py scope`
- **THEN** 命令提示先补角色表，不返回“全部归属正常”

### Requirement: Lead 不代做实现

多批或多轮任务的主协调者 SHALL 只做拆解、派发、门禁、验收组织和汇报；实现和返工 SHALL 由对应实现角色完成。审查者发现主协调者直接改产品代码时 SHALL 记为必须修问题。

#### Scenario: 返工派回原实现者

- **WHEN** 审查发现 `impl-backend` 的实现有问题
- **THEN** 返工任务发给 `impl-backend`（或其后继 `impl-backend-2`），主协调者不直接改产品代码

#### Scenario: 主协调者改代码

- **WHEN** 审查者发现产品代码改动不在任何实现角色的写范围内，或由主协调者直接修改
- **THEN** 审查报告记为必须修问题，要求改由对应实现角色完成并留下派发记录

### Requirement: done 之后继续工作

任务登记 `done` 之后，新的行为改动 SHALL 新建任务继续，不得在原任务上追加实现或只写 `progress.md`。新任务按 tiny/regular/GTO 定验证强度：tiny 至少跑测试并登记，不强制独立审查/验收；regular 走完整流程。

#### Scenario: done 后补一个小改动

- **WHEN** 已 `done` 的任务需要补一个不改变行为的小改动
- **THEN** 新建 tiny 任务，改完跑测试、登记 `implemented`/`done` 并汇报；新任务 `progress.md` 记录“后续任务”关系

#### Scenario: done 后改行为

- **WHEN** 已 `done` 的任务需要改变行为或契约
- **THEN** 新建 regular（或 GTO）任务，按对应流程重新走文档、测试、审查、验收
