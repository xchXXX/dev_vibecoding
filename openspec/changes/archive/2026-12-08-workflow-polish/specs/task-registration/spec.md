# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
