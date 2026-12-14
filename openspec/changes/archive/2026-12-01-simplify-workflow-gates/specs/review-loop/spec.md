# Spec Delta

## REMOVED Requirements

### Requirement: 审查者和验收者在任务内复用
**Reason**: 原需求中的“同一审查者跨批次”与取消分批冲突，统一替换为任务内最终审验复用。
**Migration**: 由下方新增需求 `最终审验与返工复查复用同一角色` 替代。

### Requirement: 代码审查和产品验收回答不同的问题
**Reason**: 场景名称及表述按单次整单审验与白名单覆盖收口。
**Migration**: 由下方新增需求 `最终审查与验收职责分离` 替代。

## ADDED Requirements

### Requirement: 最终审验与返工复查复用同一角色

regular 与 GTO 任务均只在全部实现完成后进行一次最终独立代码审查和一次最终独立验收（不设中途分批审查）。同一任务出现返工复查或复验时，SHALL 交回同一 `reviewer` 或 `acceptor` 的原 agentId 续聊；换人必须用 `-2` 后缀并在 `progress.md` / `steps start` 写原因。审查者与验收者是不同角色，不把验收合并给只读审查者。

#### Scenario: 全部完成后统一最终审验

- **WHEN** GTO 任务的所有并行和串行实现步骤全部完成
- **THEN** 统一进入一次 `reviewer` 代码审查，通过后进入一次 `acceptor` 黑盒验收

#### Scenario: 平台不能续聊

- **WHEN** 平台发消息失败、原代理被停掉或线程不足
- **THEN** 换新审查者或验收者，交接包带上已通过结论、上一轮问题清单和 diff 范围，`progress.md` 写明原因

### Requirement: 最终审查与验收职责分离

regular 与 GTO 任务 SHALL 保留不同代理执行的一次最终独立代码审查和一次最终独立验收。审查者 SHALL 聚焦代码逻辑、契约、改动范围、边界条件以及白名单关键逻辑是否有必要测试覆盖；SHALL NOT 逐条重跑验收场景或承担目标 Agent 的黑盒互动。验收者 SHALL 从真实产品入口操作并记录各验收点的用户可观察结果。双方 SHALL 复用仍有效的测试和轨迹证据，不重复证明同一事实。

#### Scenario: 整单一次审查和一次验收

- **WHEN** 一个 regular 或 GTO 任务的实现步骤全部完成
- **THEN** 一名独立审查者检查改动与逻辑，一名不同的独立验收者核对真实用户行为，各做一轮整单把关

#### Scenario: 审查者使用验收点

- **WHEN** 审查者阅读方案里的验收点
- **THEN** 它用验收点定位相关实现与测试，不把验收者的逐项用户行为验证重复执行一遍

#### Scenario: 验收者复用有效测试

- **WHEN** 相关自动化测试已有同一输入版本的有效记录
- **THEN** 验收者引用该结果并将操作集中在尚未从真实入口验证的用户场景

## MODIFIED Requirements

### Requirement: P2 必须修复与复审轮不新增阻塞项

审查者 SHALL 在第 1 轮把所有问题分成必须修和 P2；P2 SHALL 记入 `progress.md` 并在本任务内修复，不得冻结遗留。P2 SHALL 包括审查者、验收者、主协调者自己发现或造成的问题。同一任务第 2 轮复审起，审查者 SHALL 只新增“上一轮修复引入的回归”或“原必须修/P2 未修好”为阻塞性问题；其余新发现仍记入清单，仍在 done 前修完。P2 修完后 SHALL 由原审查者复查，复查结果 SHALL 登记 `review`；`review:pass` 之后 MAY 再登记一次 `review` 表示复查，不能只口头复查。任务 `done` 前 P2 SHALL 清零。P2 需要新范围或用户不想扩大时，由用户决定是否另立任务，审查者或主协调者 SHALL NOT 自行冻结。

#### Scenario: P2 修完后的复查

- **WHEN** 实现者修完 P2，交回原审查者复查
- **THEN** 复查结果登记 `review --result pass|fail`（review:pass 之后可再登一次 review），`progress.md` 出现对应复查记录，不能只口头复查

#### Scenario: 主协调者自己的问题

- **WHEN** 主协调者（Lead）自己发现或造成了问题
- **THEN** 同样记入 P2 清单并在 done 前修复；不能以“是我写的/我协调的”为由跳过

#### Scenario: 第 1 轮分类

- **WHEN** 全部实现完成后审查者进行第 1 轮审查
- **THEN** 报告按必须修/P2 分组，`progress.md` 记录 P2 清单和状态

#### Scenario: 第 2 轮发现新问题

- **WHEN** 复审时发现一个不在上一轮清单里的新问题
- **THEN** 记入清单，仍要在 done 前修完，但不在本轮扩大返工阻塞

#### Scenario: 复审通过说明

- **WHEN** 审查通过并登记 `review --result pass`
- **THEN** 登记说明写“必须修 0 条，P2 N 条，已修 X 条”；done 前 P2 必须清零

### Requirement: 验收按 AC 验证并不重跑全量

验收者 SHALL 按方案里的验收点逐条黑盒验证，记录每条 AC 的结论和证据；SHALL 写 `acceptance.md`（平台只读时由主协调者逐字转录验收者报告并注明来源）；验收脚本 SHALL 落盘到 `tests/acceptance/` 或任务目录，不得只贴 stdin 输出；存在角色表时 SHALL 附 `task.py scope` 输出（路径→角色）。验收者 SHALL 核对已有测试的命令、代码版本、结果并抽查关键点，但 SHALL NOT 运行或重复运行全量测试。发现不通过时给出可执行复现，修完由原验收者只复验未通过和受影响点。

#### Scenario: 验收执行

- **WHEN** 进入独立验收
- **THEN** 验收者逐条执行 AC、写验收记录、脚本落盘，记录证据和限制，给出通过/不通过/无法验证/待用户

#### Scenario: 验收记录作者

- **WHEN** 平台允许写文件
- **THEN** 验收者自己写 `acceptance.md`；只读时主协调者逐字转录验收者报告并注明来源

#### Scenario: 全量证据核对

- **WHEN** 主协调者已跑过最终全量
- **THEN** 验收者核对命令、代码版本、结果与当前代码一致并抽查；不运行全量、不重跑全量

#### Scenario: 验收不通过

- **WHEN** 某条 AC 不通过
- **THEN** 给复现，交回原实现者修；修完由原验收者复验该条和受影响点，不重做完整审查
