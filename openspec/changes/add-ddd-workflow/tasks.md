# Tasks

## 1. 先改定义行为的规则文档

这些文件本身就是本次改动的行为定义，必须先改成"改完后应该是什么样"，后面的实现以它们为准。

- [x] 1.1 在 `core/CONSTITUTION.md` 的"按需读取"表加一行索引（项目有 `docs/domain/` 或要做多规则复杂业务时读 skill `ddd`），只加这一行，不改"动手前"；守则加任务分级合计 169 行（上限 170）。验证：`python install.py check` 通过。
- [x] 1.2 在 `core/levels.md` 的"文档先行"那一句里补半句：采用 DDD 时领域文档也标"先改"；不新增行。验证：`python install.py check` 通过。
- [x] 1.3 在 `core/rules/file-layout.md` 加：`docs/domain/` 的用途和三份文件；采用 DDD 时代码放 `contexts/<上下文名>/`、目录名用业务能力名、内部按 domain/application/infrastructure/api 分、对外只暴露 api/、跨上下文只调 api/；`docs/contexts/map.md` 的用途。验证：`python install.py check` 通过，细则单文件不超过 60 行。
- [x] 1.4 在 `core/glossary.md` 加词：统一语言、边界（限界上下文）、不变量、上下文目录、模块地图。验证：`python install.py check` 通过。
- [x] 1.5 在 `core/templates/plan.md` 的"改造要点"和"验收点"之间加"实现路径"一节，占位符写清怎么填。验证：用 `task.py new` 建临时任务，生成的方案里有这一节。
- [x] 1.6 在 `core/templates/plan-writing.md` 写明"实现路径"怎么写：按改造要点逐条，先写选定的做法，再写具体怎么改、不合格时什么样；不写候选对比和函数名。验证：`python install.py check` 通过。

## 2. ddd 手册与安装器

- [x] 2.1 写 `skills/ddd/SKILL.md`，按顺序包含：什么情况才用（三个信号、已有项目默认不动、破例条件、试点只做一处）、首次完整与之后增量的三个分支、三份领域文档的格式、代码目录怎么组织、模块地图模板、不变量清单表格模板、实现阶段的约束话术。验证：不超过 150 行，frontmatter 含 `name: ddd` 和 description。
- [x] 2.2 在 `install.py` 的 `SKILLS` 里加 `ddd`。验证：`python install.py install --platform dsh --dry-run` 不报错，`python install.py check` 通过。

## 3. 不变量对账

先写测试并确认现在失败，再实现。

- [x] 3.1 在 `tests/test_harness.py` 加用例：全部对上时通过；测试文件不存在时拒绝；文件里没编号时拒绝；测试列为空时拒绝；无清单文件时跳过；极小任务跳过；多条不合格一次列全；列顺序变化按表头识别；无反引号也能识别。验证：`python -m unittest tests.test_harness` 跑起来，新用例如期失败。
- [x] 3.2 在 `core/tools/task.py` 的登记流程里实现核对，只在登记 `implemented`、级别不是 tiny、项目根有 `docs/domain/invariants.md` 时生效。验证：3.1 全部通过，原有单元测试仍通过。

## 4. 方案的实现路径

- [x] 4.1 在 `tests/test_harness.py` 加用例：缺"实现路径"一节的常规方案登记 plan-ready 被拒；该节为空也被拒；补上后通过；极小任务没有这一节也能登记。验证：新用例如期失败。
- [x] 4.2 在 `core/tools/task.py` 的必填章节清单加"实现路径"，极小任务那份清单不加。验证：4.1 通过，原有测试仍通过。

## 5. 黑盒测试场景

- [x] 5.1 新增 `evals/dsh-blackbox/prompts/ddd.md` 和 `evals/dsh-blackbox/fixtures/ddd/`：一个带 `docs/domain/invariants.md` 的小项目，提示只写业务、不提规则和期望动作。验证：`run.ps1 -Scenario ddd -DryRun` 打印的命令里没有规则提示。
- [x] 5.2 在 `evals/dsh-blackbox/README.md` 加 ddd 场景的判定清单：有没有先读领域文档、有没有按增量只确认受影响部分、没配测试时有没有被门禁拦住。验证：README 里能查到这些判定项。

## 6. 整体验证与黑盒测试

- [ ] 6.1 跑 `python install.py check` 与 `python -m unittest discover -s tests`，两项都通过。
- [ ] 6.2 从仓库安装到临时 target 并核对最新 harness：`python install.py install --platform dsh --target .tmp/blind-dsh --force`，再跑 `verify-harness.ps1 -Target .tmp/blind-dsh -JsonOut .tmp/blind-evidence/harness.json`，退出码 0 且指纹记录进 progress.md。验证：指纹与仓库一致。
- [ ] 6.3 重新安装到 `~/.dsh`（`python install.py install --platform dsh`），让本地 dsh 新会话加载最新规则，再用新的 DSH 会话跑 ddd 黑盒场景（本地 dsh 开新会话即可，不用 headless、不需要 API key；被测试项目用 `setup.ps1 -Scenario ddd` 准备，提示用 `prompts/ddd.md`）。安装前需用户确认；轨迹和产物留档。
- [ ] 6.4 由独立判定人按 5.2 的清单逐条判定 6.3 的轨迹，判定结论和 harness 指纹写进 `acceptance.md`。验证：每条判定有轨迹或产物证据。

## Workflow follow-up

- 独立审查、独立验收通过后，`openspec archive add-ddd-workflow`，把行为并进 `openspec/specs/`。
- 归档后确认主 specs 下四个能力内容完整，Purpose 不是占位符。
