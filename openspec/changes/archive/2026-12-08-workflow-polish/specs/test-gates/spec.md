# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: tiny 任务只跑覆盖改动点的最小核对

`tiny` 级别任务 SHALL 只执行直接覆盖改动点的一条最小核对命令（如语法检查或单条受影响测试），SHALL NOT 借机拉起全仓测试或无关套件；任务目录的临时文件按 `.tmp/<任务号>/` 隔离，由 `lead` 在审验通过后、`done` 前只清理一次性探针/调试脚本与临时项目副本。

#### Scenario: tiny 任务执行最小核对

- **WHEN** 助手完成一个 `tiny` 级别的一行配置或局部微调
- **THEN** 仅运行直接覆盖该改动点的单条检查或定向用例，不执行全量回归套件
