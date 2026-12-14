# Spec Delta

## Purpose

把领域不变量清单和测试对账，在登记实现完成时强制执行，防止实现为了通过验收而绕开业务规则。

## ADDED Requirements

### Requirement: 登记实现完成时对账不变量

项目存在 `docs/domain/invariants.md` 时，阶段登记工具 SHALL 在登记 `implemented` 之前核对清单里的每一条不变量，全部对上才允许登记；项目不存在该文件时 SHALL 不做任何检查。

#### Scenario: 全部对上，登记通过

- **WHEN** 不变量清单里每条都指到一个存在的测试文件，且该文件里出现这条不变量的编号，助手登记 `implemented`
- **THEN** 登记成功，行为跟现在一样

#### Scenario: 不变量指到的测试文件不存在

- **WHEN** 某条不变量的"测试"列指向一个不存在的文件，助手登记 `implemented`
- **THEN** 登记被拒绝，提示里点名这条不变量的编号和缺失的文件路径

#### Scenario: 测试文件里没有这条不变量

- **WHEN** 测试文件存在，但内容里没有出现该不变量的编号，助手登记 `implemented`
- **THEN** 登记被拒绝，提示里说明这个文件没有覆盖这条不变量

#### Scenario: 清单里还有没配测试的不变量

- **WHEN** 某条不变量的"测试"列是空的，助手登记 `implemented`
- **THEN** 登记被拒绝，指出这条不变量还没有对应的测试

#### Scenario: 项目没有不变量清单

- **WHEN** 项目里没有 `docs/domain/invariants.md`，助手登记 `implemented`
- **THEN** 不做这项检查，登记按原有规则处理

#### Scenario: 极小任务跳过这项检查

- **WHEN** 任务级别是极小任务（tiny），项目里有不变量清单，助手登记 `implemented`
- **THEN** 不做这项检查，因为极小任务的定义就是不改变程序行为

### Requirement: 不变量清单的格式

不变量清单 SHALL 是标准 Markdown 表格：一行表头、一行分隔行，每列用竖线分隔，三列依次为编号、不变量、测试。编号写成 `INV-` 加数字；测试列写测试文件路径，建议用反引号包住，让渲染成代码样式。表格以外的说明文字不参与核对。

#### Scenario: 表格在 Markdown 里能正常渲染

- **WHEN** 用 Markdown 预览打开 `docs/domain/invariants.md`
- **THEN** 每条不变量显示为表格的一行，编号、说明、测试路径各占一列，不会因为缺分隔行或竖线数量不一致而整段退化成纯文本

#### Scenario: 测试路径加不加反引号都能识别

- **WHEN** 测试列写成 `` `tests/domain/test_order.py` `` 或直接写 `tests/domain/test_order.py`
- **THEN** 两种写法都能被核对接上，反引号只是渲染效果更好，不是硬要求

#### Scenario: 清单格式不对

- **WHEN** 表格里有一行没有编号列，或编号不形如 `INV-` 加数字，助手登记 `implemented`
- **THEN** 登记被拒绝，并给出一段可直接复制替换的正确表格写法（含表头和分隔行）

### Requirement: 拒绝时给出可执行的下一步

拒绝登记时，提示 SHALL 说清缺哪几条、每条缺什么，让助手知道该补测试还是该补清单。

#### Scenario: 多条同时不合格

- **WHEN** 好几条不变量同时不合格，助手登记 `implemented`
- **THEN** 提示里一次列出全部不合格的编号和各自的缺失原因，不只报第一条
