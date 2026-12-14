# Spec Delta

## MODIFIED Requirements

### Requirement: 全量回归只在指定门禁点运行

全量测试 SHALL NOT be a default requirement for a task. Each task SHALL run tests covering the changed behavior and its known direct callers, plus any existing contract subset that covers the change. A full suite MAY run when the project explicitly requires it, or when the impact cannot be bounded with available targeted tests and the reason is recorded in the plan or progress. Shared-contract changes do not by themselves require a full suite. When a full suite runs, one assigned owner SHALL execute it once and record the command, scope, result, and code version. Reviewers and acceptors SHALL reuse that evidence. Investigation SHALL use targeted tests; confirmation of a new failure SHALL run only the new test or case; acceptance SHALL NOT rerun a full suite.

#### Scenario: Ordinary change has a bounded impact

- **WHEN** a task changes one module and its direct callers are known
- **THEN** the task runs the affected tests and does not run the full suite by default

#### Scenario: 最终验收前

- **WHEN** all implementation steps are complete and the project policy requires a full suite, or the plan records why targeted tests cannot bound the impact
- **THEN** one assigned owner runs the full suite once before final acceptance and records the command, scope, result, and code version

#### Scenario: 共享契约批次收口

- **WHEN** a batch changes a shared contract such as a tool list, parameter list, version, interface field, or public component
- **THEN** the batch runs the existing affected regression and contract subset; it runs the full suite only when project policy requires that gate or the impact cannot be bounded, with the reason recorded

#### Scenario: 普通批次

- **WHEN** a batch changes business logic, a UI, or documentation without changing a shared contract
- **THEN** it runs affected regression and any existing relevant contract subset, and does not run a full suite by default

#### Scenario: 整单没有共享契约批次

- **WHEN** no batch in the task changes a shared contract
- **THEN** the task runs a full suite only if project policy requires one or the recorded test scope cannot bound the impact

#### Scenario: 方案列明门禁点

- **WHEN** the plan is approved
- **THEN** it names the affected test scope and any existing contract subset, and states whether a full suite is required with its reason

#### Scenario: 确认红测试

- **WHEN** a new test must be confirmed as failing before implementation
- **THEN** only the new case or test file is run, without a full-suite baseline

#### Scenario: 看现有测试现状

- **WHEN** the team checks current test status during investigation
- **THEN** it runs a specific test file or case rather than a full discovery command

#### Scenario: Project policy requires a full suite

- **WHEN** the target project explicitly requires a full suite for this change
- **THEN** the plan records that requirement, one owner runs the suite once, and the other roles reuse its result

#### Scenario: Impact cannot be bounded

- **WHEN** the team cannot identify a sufficient targeted test set and records why
- **THEN** one owner runs the full suite once and records its command, scope, result, and code version

#### Scenario: Confirming a new regression

- **WHEN** a new or reviewer-provided test must be shown failing
- **THEN** only that test or its new test file is run

#### Scenario: Acceptance checks test evidence

- **WHEN** independent acceptance begins
- **THEN** the acceptor checks the recorded test evidence and samples relevant results without rerunning the full suite

#### Scenario: 验收核对全量证据

- **WHEN** a full suite was required and recorded before acceptance
- **THEN** the acceptor verifies its command, code version, and result and samples relevant outcomes without rerunning it; if no full suite was required, acceptance does not invent one

### Requirement: 旧失败的处理

任务 SHALL NOT 设置开工前全量基线。全量或定向测试出现失败时，SHALL 判断失败是否涉及本次改动。本次引入的失败 SHALL 修复；修复后 SHALL 运行该失败用例和受影响回归。只有项目仍明确要求当前代码版本运行全量，或影响无法由定向测试界定且原因已记录时，才运行当前版本全量。与本次改动无关的旧失败 SHALL 记录但不阻塞任务，除非用户要求修复；必要时只对失败用例做定向复现，不重跑全量。

#### Scenario: 本次引入的失败

- **WHEN** 失败用例覆盖本次改动涉及的模块、契约或期望值
- **THEN** 视为本次引入并修复；修复后运行该失败用例和受影响回归，只有项目仍明确要求当前版本全量或影响无法界定且已记录原因时才运行全量

#### Scenario: 旧失败

- **WHEN** 失败用例与本次改动范围无关，且改动前已有记录或现象
- **THEN** 记录为旧失败且不阻塞本任务；汇报中列出，由用户决定是否另立任务修复

### Requirement: 契约一致性测试子集

每个批次收口 SHALL 运行受影响回归和仅覆盖本次变更的项目已有契约一致性测试子集，用于检查受影响的跨文件计数、清单、版本号或接口字段漂移。没有适用的现成子集时 SHALL 只跑受影响回归并记录“无适用契约子集”及原因；SHALL NOT 临时新建测试层来替代。

#### Scenario: 存在契约子集

- **WHEN** 项目已有契约一致性测试且覆盖本次变更
- **THEN** 批次收口只运行受影响回归和覆盖本次变更的子集，并将结果记入 `progress.md`

#### Scenario: 项目没有契约子集

- **WHEN** 项目没有覆盖本次变更的契约一致性测试
- **THEN** 只跑受影响回归，在 `progress.md` 说明“无适用契约子集”及原因，不临时造测试层

### Requirement: 同一命令同一代码版本只跑一次

The task SHALL identify each test run by its command, test scope, relevant code and test inputs, and relevant configuration. Before running a test, an assigned owner SHALL check whether the same run is already active or has a valid result. Only one owner SHALL execute an equivalent run at a time. Results SHALL record the command, scope, relevant input version or fingerprint, outcome, and owner in the shared task record. A code change invalidates only the evidence whose recorded relevant inputs were affected. Unrelated changes SHALL NOT invalidate unaffected test evidence. A new AI black-box attempt after a repair SHALL use a fresh session.

#### Scenario: Another role requests an active test

- **WHEN** a second role requests a test with the same command, scope, and relevant inputs while it is already running
- **THEN** it reuses the active run's owner and result instead of starting a duplicate run

#### Scenario: Existing evidence still applies

- **WHEN** another role requests a completed test and its recorded relevant inputs are unchanged
- **THEN** the role reuses the recorded result without rerunning the command

#### Scenario: 复用已有结果

- **WHEN** an implementation agent has already run a test command on the same relevant code, test, and configuration inputs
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
