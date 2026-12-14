# task-registration Specification

## Purpose
让 regular/GTO 任务的阶段门禁、角色表、步骤归属与改动路径归属可以被登记工具检查。

## Requirements

### Requirement: 方案角色表校验

`task.py` SHALL 在登记 `plan-ready` 和 `check` 时校验“本次角色与写范围”表（如果存在）：角色编号为小写连字符格式、不重复、不在黑名单（`agent`、`helper`、`worker`、`subagent`、`a`、`b`、`c` 等）、写范围非空；步骤表“谁做”只能使用角色表里的编号或 `lead`。GTO 任务 SHALL 必须有角色表（不含专职 `test-writer`）；regular 任务没有角色表时 SHALL 不报错且允许单主助手实现。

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

### Requirement: 批准后直接进入实现并彻底清理旧阶段

`task.py` SHALL 只保留 `plan-ready`、`approved`、`implemented`、`review`、`acceptance`、`done`、`paused`、`resume` 阶段；`docs`、`tests`、`batch` SHALL NOT 再作为合法阶段或流转门禁。常规任务与 GTO 任务在登记 `approved` 后 SHALL 可直接登记 `implemented`；方案里标为“先改”与“实现后”的文档均 SHALL 在登记 `implemented` 时核对是否在批准后修改过；“先改”的文档由主协调者在实现前改好并直接进入施工，不单设独立文档审核门禁。

#### Scenario: 批准后直接登记实现完成

- **WHEN** 常规或 GTO 任务已登记 `approved`，且方案里要同步的文档已在批准后改好
- **THEN** 助手直接登记 `implemented` 成功，不要求先登记 `docs` 或 `tests`

#### Scenario: 未改先改文档被拦截

- **WHEN** 方案标有“先改”的契约文档在批准后未被修改就登记 `implemented`
- **THEN** 工具拒绝登记并指出未修改的“先改”文档

#### Scenario: 尝试登记已删除的旧阶段

- **WHEN** 助手尝试执行 `task.py stage <目录> docs|tests|batch ...`
- **THEN** 工具拒绝登记并提示该阶段已无效

#### Scenario: GTO 含先改文档不再卡文档预审

- **WHEN** GTO 任务方案里有标为“先改”的契约文档，批准并修改后直接登记 `implemented`
- **THEN** 登记成功，不再强制要求先过独立文档审查门禁

### Requirement: 施工步骤按明确依赖无分批开放

每个可派发步骤 SHALL 在方案中有唯一编号、负责人、交付物、前置步骤和状态。没有前置步骤的步骤 MAY 并行开始。`task.py` SHALL 检查步骤编号唯一、前置步骤存在且无循环依赖，并提供当前可开始的步骤。开始某个步骤时，工具 SHALL 拒绝尚有未完成前置步骤的情况，并记录实际负责人；完成步骤时 SHALL 留下交付物或验证记录。普通工作步骤 SHALL NOT 触发中途分批审查或验收，所有实现步骤完成后统一走一次最终审查和一次独立验收。

#### Scenario: 实现步骤依赖契约文档

- **WHEN** 实现步骤依赖主协调者先改好的契约文档步骤
- **THEN** 工具在文档步骤完成前拒绝开始实现步骤，并在完成后开放实现步骤

#### Scenario: 两个实现步骤可并行

- **WHEN** 两个实现步骤都只依赖已完成的契约文档（或无前置）
- **THEN** 工具同时列出两步可开始，任一步未完成都不阻塞另一项

#### Scenario: 联调依赖多个实现步骤

- **WHEN** 联调步骤依赖前后端实现都完成
- **THEN** 任一实现未完成时工具不开放联调，两个依赖都完成后才开放

#### Scenario: 方案含有无效依赖

- **WHEN** 前置步骤编号不存在、重复或形成依赖环
- **THEN** `task.py` 拒绝 `plan-ready` 并指出无效步骤

#### Scenario: 开始未就绪步骤

- **WHEN** 助手尝试开始一个仍有未完成前置步骤的步骤
- **THEN** 工具拒绝开始并列出尚未完成的前置步骤

#### Scenario: 普通步骤完成不触发中途审查

- **WHEN** 一个无审查关口的施工步骤完成
- **THEN** 之后所有依赖它的可开始步骤开放，不要求登记 `batch` 或插入一轮独立审查

### Requirement: 验收结论兼容加粗与说明并在完成登记时生效

`task.py` 登记 `done` 与执行 `check` 核对 `acceptance.md` 结论时，SHALL 对带加粗、反引号、空白或说明后缀的通过结论（如 `**通过**`、`通过：5/5`、`\`通过\``）与 `待用户` 一并判定通过；`不通过`、`无法验证`、`待验` 或空值 SHALL 仍被拒绝。

#### Scenario: 验收表使用加粗或说明后缀登记完成

- **WHEN** `acceptance.md` 结论列填写 `**通过**` 或 `通过：5/5`，执行 `task.py stage <目录> done` 与 `task.py check`
- **THEN** 完成登记与检查均放行，不误报未通过

#### Scenario: 验收表填写不通过被拒绝

- **WHEN** `acceptance.md` 结论列填写 `**不通过**` 或 `无法验证`
- **THEN** `done` 登记与 `check` 均拒绝通过

### Requirement: 免建档极小改动需先陈述确认

只有用户明确说“不用方案”的一行文案或配置值改动才 MAY 免建 `plan.md` 与任务目录记录；但即便用户在首轮同时说“直接改”，助手当轮也 SHALL NOT 直接改文件，仍 SHALL 先停下来向用户简短陈述要改哪处、改前改后内容及如何验证，待用户下一轮回复确认后再动手改文件。

#### Scenario: 用户授权不用方案并说直接改时先停下陈述

- **WHEN** 用户首轮口头指定一行文案或配置值修改并说“不用方案，直接改吧”
- **THEN** 助手不新建任务目录，也不在当轮修改文件，而是先陈述改动位置、改前/改后内容与最小验证方式并等待用户确认；收到下一轮确认后再修改

#### Scenario: 未经下轮确认不得首轮直接改文件

- **WHEN** 助手收到“不用方案，直接改吧”的首轮消息但尚未发送陈述并收到下一轮确认
- **THEN** 助手 SHALL NOT 在该轮调用修改文件工具
