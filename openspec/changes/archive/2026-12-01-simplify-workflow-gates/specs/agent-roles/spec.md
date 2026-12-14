# Spec Delta

## REMOVED Requirements

### Requirement: 多批或多轮任务使用固定角色并复用
**Reason**: 取消分批后不再存在跨批次创建与复用语义，改为按任务内固定角色复查与返工复用。
**Migration**: 由下方新增需求 `固定角色与返工复查复用` 替代。

### Requirement: 方案角色表与步骤归属
**Reason**: 原需求要求多批 regular 拆 `impl-*` 且不准 Lead 实现，与“regular 一律单主助手实现、只有 GTO 拆 `impl-*`”冲突。
**Migration**: 由下方新增需求 `按任务级别界定角色表与步骤归属` 替代。

### Requirement: Lead 不代做实现
**Reason**: 收窄为仅 GTO 任务由 `impl-*` 实现，regular 任务由主助手直接实现和返工。
**Migration**: 由下方新增需求 `GTO 由实现代理施工、regular 由主助手施工` 替代。

## ADDED Requirements

### Requirement: 固定角色与返工复查复用

GTO 任务或存在多轮返工的审查/验收流程 SHALL 为每个已建子代理角色在任务内只创建一次代理；后续返工或复查 SHALL 用 `send_message` 续聊同一个原 agentId，不重建。换人必须用 `-2` 后缀，并在 `steps start` 记录原因和交接包。单轮即可结束的角色 MAY 使用一次性子代理。

#### Scenario: 返工与复查复用同一代理

- **WHEN** 最终审查发现实现有问题需要返工和复查
- **THEN** 返工发回原实现代理、复查发回原 `reviewer` 的原 agentId 续聊，不新建代理

#### Scenario: 单轮允许一次性

- **WHEN** 审查或验收一轮即通过
- **THEN** 允许使用一次性子代理，不强制建持久角色

#### Scenario: 原代理不可用

- **WHEN** 原审查者或实现者被停掉、平台线程不足、会话断开，或上下文过长无法继续
- **THEN** 按交接包换人：交接包包含方案摘要、已通过结论、上一轮问题清单、`git diff` 范围；在 `steps start` 记录原因和交接内容

### Requirement: 按任务级别界定角色表与步骤归属

方案的“施工流程”节 SHALL 包含“本次角色与写范围”表，列为角色编号、做什么、写范围；GTO 任务 SHALL 必填且至少包含实现角色（不设专职 `test-writer`）；regular 任务可选且允许全部实现与返工由主助手完成。步骤表的“谁做”列 SHALL 只使用角色表中的编号或 `lead`，GTO 任务的实现和返工步骤 SHALL NOT 写 `lead`。

#### Scenario: GTO 缺少角色表

- **WHEN** GTO 任务的方案没有角色表，助手登记 `plan-ready`
- **THEN** 登记被拒绝，提示补“本次角色与写范围”表

#### Scenario: regular 不写角色表或由主助手实现

- **WHEN** regular 任务没有角色表，或实现与返工步骤均由 `lead` 执行
- **THEN** 登记 `plan-ready` 通过，不强制拆出 `impl-*`

#### Scenario: 步骤 owner 未登记

- **WHEN** 角色表只有 `impl-backend` 和 `reviewer`，步骤表“谁做”出现 `impl-web`
- **THEN** 登记被拒绝，指出该步骤的角色编号不在角色表内

### Requirement: GTO 由实现代理施工、regular 由主助手施工

GTO 任务的主协调者 SHALL 只做拆解、派发、文档对齐、门禁、验收组织和汇报；产品代码及对应模块的白名单测试实现和返工 SHALL 由对应 `impl-*` 角色完成，GTO 实现/返工步骤“谁做”SHALL NOT 是 `lead`。regular 任务不强制拆出 `impl-*`，主助手 MAY 直接完成全部实现、必要测试与返工。

#### Scenario: GTO 返工派回原实现者

- **WHEN** GTO 任务最终审查发现 `impl-backend` 的实现有问题
- **THEN** 返工任务发给 `impl-backend`（或其后继 `impl-backend-2`），主协调者不直接改产品代码

#### Scenario: regular 返工由主助手完成

- **WHEN** regular 任务审查或验收发现问题
- **THEN** 主助手直接修改代码和必要测试，再交回原 `reviewer` / `acceptor` 复验

## MODIFIED Requirements

### Requirement: 派发记录与写范围核对

`progress.md` SHALL 通过 `task.py steps start/complete` 记录每次派发的步骤、角色编号、实际代理、前置条件与交付证据。同一文件 SHALL 只有一个写角色；角色表的写范围 SHALL NOT 重叠。`acceptance.md`、`tests/acceptance/` SHALL 归 `acceptor`；`lead` 在 GTO 任务中写范围不含产品实现文件与 `acceptance.md`（若多端并行需要先写共享契约桩测试，可在角色表为 `lead` 明确划定契约桩路径）。`task.py scope <任务目录> <路径...>` SHALL 输出每个路径属于哪个角色；路径不属于任何角色或任务没有角色表时给出明确提示。

#### Scenario: 派发记录完整

- **WHEN** 主协调者按依赖图把实现步骤派给 `impl-backend` 并完成交付
- **THEN** `progress.md` 出现对应步骤的 `step_start` 与 `step_complete` 事件记录

#### Scenario: 同一文件两个写角色

- **WHEN** 角色表里两个角色的写范围覆盖同一个文件
- **THEN** 登记或审查记为必须修，要求收窄写范围；同一文件只留一个写角色

#### Scenario: Lead 写验收记录

- **WHEN** `lead` 的写范围包含 `acceptance.md`，或 Lead 直接写了验收记录（不是只读时逐字转录）
- **THEN** 审查记为必须修：验收记录归 `acceptor`，Lead 不直接写

#### Scenario: 改动路径越界

- **WHEN** `impl-backend` 的写范围是 `modules/sfe-core/`，收口时对 `modules/web/src/board.tsx` 执行 `task.py scope`
- **THEN** 命令指出该路径属于前端角色（或不在任何角色写范围内），不静默通过

#### Scenario: 任务没有角色表

- **WHEN** 任务没有“本次角色与写范围”表，助手执行 `task.py scope`
- **THEN** 命令提示先补角色表，不返回“全部归属正常”

### Requirement: done 之后继续工作

任务登记 `done` 之后，新的行为改动 SHALL 新建任务继续，不得在原任务上追加实现或只写 `progress.md`。新任务按 tiny/regular/GTO 定验证强度：tiny 只跑已有验证并登记 `implemented`/`done`，不强制独立审查/验收；regular/GTO 走先方案批准、实施和最终独立审查与验收。

#### Scenario: done 后补一个小改动

- **WHEN** 已 `done` 的任务需要补一个不改变行为的小改动
- **THEN** 新建 tiny 任务，改完跑验证、登记 `implemented`/`done` 并汇报；新任务 `progress.md` 记录“后续任务”关系

#### Scenario: done 后改行为

- **WHEN** 已 `done` 的任务需要改变行为或契约
- **THEN** 新建 regular（或 GTO）任务，按对应流程先批准方案，再实施并走最终独立审查与验收
