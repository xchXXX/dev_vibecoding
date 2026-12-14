# test-gates Specification

## Purpose
把全量回归放在正确的门禁点，并保证同一条测试命令、同一代码版本只跑一次，避免重复劳动和过期证据。

## Requirements

### Requirement: 契约一致性测试子集

任务收口 SHALL 运行受影响回归和仅覆盖本次变更的项目已有契约一致性测试子集，用于检查受影响的跨文件计数、清单、版本号或接口字段漂移。没有适用的现成子集时 SHALL 只跑受影响回归并说明“无适用契约子集”及原因；SHALL NOT 临时新建测试层来替代。

#### Scenario: 存在契约子集

- **WHEN** 项目已有契约一致性测试且覆盖本次变更
- **THEN** 收口只运行受影响回归和覆盖本次变更的子集，并将结果记入 `progress.md`

#### Scenario: 项目没有契约子集

- **WHEN** 项目没有覆盖本次变更的契约一致性测试
- **THEN** 只跑受影响回归，在 `progress.md` 说明“无适用契约子集”及原因，不临时造测试层

### Requirement: 同一命令同一代码版本只跑一次

The task SHALL identify each shared formal regression or full-suite gate run by its command, test scope, relevant code and test inputs, and relevant configuration. Before running a shared regression or full-suite gate in a multi-agent task, an assigned owner SHALL check via `task.py test-run claim` whether the same run is already active or has a valid result. Only one owner SHALL execute an equivalent run at a time. Results SHALL record the command, scope, relevant input version or fingerprint, outcome, and owner in the shared task record. Exploratory probes in `.tmp/`, syntax or spec validation commands, build/packaging scripts, and single-agent local runs SHALL NOT be registered via `test-run`. A code change invalidates only the evidence whose recorded relevant inputs were affected. Unrelated changes SHALL NOT invalidate unaffected test evidence. A new AI black-box attempt after a repair SHALL use a fresh session.

#### Scenario: Another role requests an active test

- **WHEN** a second role requests a shared regression test with the same command, scope, and relevant inputs while it is already running
- **THEN** it reuses the active run's owner and result instead of starting a duplicate run

#### Scenario: Existing evidence still applies

- **WHEN** another role requests a completed test and its recorded relevant inputs are unchanged
- **THEN** the role reuses the recorded result without rerunning the command

#### Scenario: 复用已有结果

- **WHEN** an implementation agent has already run a shared regression test command on the same relevant code, test, and configuration inputs
- **THEN** Lead, reviewer, and acceptor reuse the recorded command, scope, result, and code version instead of rerunning it

#### Scenario: 代码变了

- **WHEN** code changes after evidence was recorded
- **THEN** only evidence whose recorded relevant inputs were affected becomes stale, and one owner reruns each affected test scope once

#### Scenario: 审查者复现

- **WHEN** a reviewer needs to verify a reported issue
- **THEN** the reviewer runs only that issue's reproduction or new focused case and does not rerun a full suite or another role's completed command

#### Scenario: A repair changes tested inputs

- **WHEN** a repair changes an input covered by a recorded targeted test
- **THEN** only the affected test scope is invalidated and assigned to one runner

#### Scenario: A change is outside tested inputs

- **WHEN** a code change does not affect the recorded inputs or dependencies of an existing test result
- **THEN** that result remains valid and may be reused

#### Scenario: 探针校验与打包不记入 test-run

- **WHEN** 助手在开发过程中运行 `.tmp/` 临时探针、OpenSpec 校验、构建打包或单人局部试跑
- **THEN** 直接运行并按需摘要即可，不调用 `test-run claim/finish` 撑大 `progress.md`

### Requirement: 全量由主协调者执行，验收复用证据

最终全量（仅在明文要求或影响不可界定时）SHALL 由主协调者负责并执行一次（可以委托一人代跑，只执行一次）；`impl-*` 不跑 `discover` 全量；审查者和验收者 SHALL NOT 运行或重复运行全量。验收者 SHALL 核对命令、代码版本、结果，并抽查关键用例。

#### Scenario: 主协调者执行

- **WHEN** 最终验收前确实需要全量
- **THEN** 主协调者负责并执行一次，记录执行人、次数、版本和证据；实现者、审查者、验收者不重复跑

#### Scenario: 验收复用

- **WHEN** 验收开始
- **THEN** 验收者核对全量证据与当前代码版本一致，抽查失败点或关键用例，不重跑全量

### Requirement: 旧失败的处理

任务 SHALL NOT 设置开工前全量基线。全量或定向测试出现失败时，SHALL 判断失败是否涉及本次改动。本次引入的失败 SHALL 修复；修复后 SHALL 运行该失败用例和受影响回归。只有项目仍明确要求当前代码版本运行全量，或影响无法由定向测试界定且原因已记录时，才运行当前版本全量。与本次改动无关的旧失败 SHALL 记录但不阻塞任务，除非用户要求修复；必要时只对失败用例做定向复现，不重跑全量。

#### Scenario: 本次引入的失败

- **WHEN** 失败用例覆盖本次改动涉及的模块、契约或期望值
- **THEN** 视为本次引入并修复；修复后运行该失败用例和受影响回归，只有项目仍明确要求当前版本全量或影响无法界定且已记录原因时才运行全量

#### Scenario: 旧失败

- **WHEN** 失败用例与本次改动范围无关，且改动前已有记录或现象
- **THEN** 记录为旧失败且不阻塞本任务；汇报中列出，由用户决定是否另立任务修复

### Requirement: 按四类白名单与实现归属编写轻量测试

日常开发默认 SHALL NOT 强迫为每次改动新写测试，但改完代码后仍 SHALL 运行受影响的已有快测试确认无回归。仅当改动命中以下四类高价值场景之一时，SHALL 编写少量轻量快测试（每点通常 1~3 个核心用例，禁止无意义的排列组合或拖慢成重型集成套）：
1. Bug 修复：先写 1 个最小复现失败测试并确认失败，再修复并跑绿；
2. 状态机、权限、门禁、解析校验等已冻结规则：每条规则写 1 个正例与 1~2 个关键边界反例（先写或实现后即补）；
3. 跨模块或对外共享契约变更：锁死输入输出格式与兼容边界；
4. 不可逆或高事故成本兜底路径（防误删、并发幂等、失败回滚等）。

必要测试 SHALL 由实际编写该部分代码的角色完成（单人任务由主助手写，GTO 由对应 `impl-*` 写；多端并行需对齐接口时，Lead MAY 预先写 3~5 条极简共享契约桩）。项目 SHALL NOT 设置专职前置 `test-writer`。

#### Scenario: 普通 UI 或胶水改动不新写测试

- **WHEN** 任务仅调整样式文案、简单配置或普通透传逻辑，不命中四类白名单
- **THEN** 助手不新写测试，仅运行受影响已有快测试并进入下一步

#### Scenario: 修 Bug 先写最小复现红测试

- **WHEN** 任务属于 Bug 修复
- **THEN** 修复前先写 1 个最小复现失败测试并确认失败，修复后验证其通过

#### Scenario: GTO 由实现代理写各自模块必要测试

- **WHEN** GTO 任务拆分前后端实现代理且各自模块命中白名单
- **THEN** 各自在自己写范围内顺手补 1~3 个快测试，不单独派发 `test-writer`

### Requirement: 按影响范围运行测试，不默认跑全量

全量测试 SHALL NOT 作为默认门禁。每个任务改完代码 SHALL 运行覆盖变更行为、已知直接调用方及既有契约子集的受影响测试。只有项目明文要求全量，或现有定向测试无法界定影响范围且记录原因时，才允许执行一次全量并复用结果；共享契约变更本身不触发全量。调查现状和确认单个新失败用例时只跑具体文件或用例；验收不重跑全量。

#### Scenario: 普通改动边界明确

- **WHEN** 任务改动边界明确且直接调用方已知
- **THEN** 只跑受影响测试，不默认跑全量

#### Scenario: 最终验收前按需跑一次全量

- **WHEN** 全部实现完成且项目明文要求全量或影响范围无法界定
- **THEN** 主协调者指定一人执行一次全量并记录命令、范围、结果与代码版本

#### Scenario: 方案列明测试范围

- **WHEN** 方案批准时
- **THEN** 方案标明受影响测试范围及是否需要全量与原因

#### Scenario: 确认复现或调查现状

- **WHEN** 调查现状或确认单个失败测试
- **THEN** 只跑具体测试文件或用例，不跑全量发现

#### Scenario: 验收核对测试证据

- **WHEN** 独立验收开始
- **THEN** 验收者核对已记录的测试证据并按需抽查，不重跑全量

### Requirement: tiny 任务只跑覆盖改动点的最小核对

`tiny` 级别任务 SHALL 只执行直接覆盖改动点的一条最小核对命令（如语法检查或单条受影响测试），SHALL NOT 借机拉起全仓测试或无关套件；任务目录的临时文件按 `.tmp/<任务号>/` 隔离，由 `lead` 在审验通过后、`done` 前只清理一次性探针/调试脚本与临时项目副本。

#### Scenario: tiny 任务执行最小核对

- **WHEN** 助手完成一个 `tiny` 级别的一行配置或局部微调
- **THEN** 仅运行直接覆盖该改动点的单条检查或定向用例，不执行全量回归套件
