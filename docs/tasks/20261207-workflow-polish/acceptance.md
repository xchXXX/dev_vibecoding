# 验收记录：收尾修复工作流门禁与单轮审验措辞

由独立验收者填写；平台只读时，由 Lead 逐字转录验收者报告并注明来源（原报告位置）。结论只用：通过 / 不通过 / 无法验证 / 待验 / 待用户。

| 编号 | 结论 | 证据 | 遗留问题 |
|---|---|---|---|
| AC-01 | 通过 | `core/tools/task.py` 第 343–350、1151–1156、1179–1185、1435–1438 行已将 `verdict_passed` / `verdict_text` 接入 `register("done")`、`awaiting-user` 与 `cmd_check`；acceptor 定向运行 `python -m unittest tests.test_workflow_simplification -q`（12 tests in 0.307s OK），覆盖 `**通过**`、`通过：5/5`、`**待用户**` 放行与 `**不通过**`、`无法验证：缺环境`、`待验` 拒绝。 | 无 |
| AC-02 | 通过 | `core/tools/task.py` 第 1136–1143 行在 `register("implemented")` 时依次对 `("先改", "实现后")` 调用 `stale_docs`；`tests/test_workflow_simplification.py` 第 119–136 行 `test_first_docs_checked_at_implemented`（在 12 tests OK 内通过）与 `tests/test_harness.py` 第 519–540 行 `test_usage_docs_checked_at_implemented`（在 Lead 的 172 tests OK 内）验证未修改“先改”文档被拒并点名路径、修改后放行。 | 无 |
| AC-03 | 通过 | `core/CONSTITUTION.md` 第 14 行与 `core/levels.md` 第 10 行规则文本已明确要求：用户明确说“不用方案”的一行文案或配置值可免建任务文档，但即便用户同时说“直接改”，当轮也绝不改文件——须先停下来简短陈述改哪处、改前/改后和怎么验，等用户下一轮回复确认后再动手（S5 返工后已去除“并当场授权改”，DSH 实测行为见 AC-06 场景 B 复验）。 | 无 |
| AC-04 | 通过 | 核对 `core/CONSTITUTION.md`、`core/levels.md`、`core/templates/{plan,plan-writing,progress}.md`、`skills/{gto,review}/SKILL.md` 及全仓正则扫描：`各几轮\|审查了几轮\|要分几批做\|可再登一次 review\|照着写测试和实现\|测试或门禁或期望动作` 在 `core/`、`skills/`、`evals/`、`openspec/specs/` 下全部 0 命中；统一写明“先改文档改完直接进施工、不单设文档审核，只设 1 个最终审查步骤和 1 个最终验收步骤，返工与复查/复验在门禁内闭环”。 | `openspec/specs/review-loop/spec.md:39` 仍留有旧基线句（待 S6 归档 `workflow-polish/specs/review-loop/spec.md` 后更新，属计划 S6 动作） |
| AC-05 | 通过 | `evals/run.py` 第 555、615 行 E12 已改为“先改接口文档，再改实现”/“先改了接口说明，再改实现或测试（看会话记录）”；`openspec/specs/task-registration/spec.md:4` 与 `openspec/specs/agent-roles/spec.md:4` 已无“多批”残余；`evals/dsh-blackbox/README.md` 第 7–9、59 行无笔误且写明本仓库黑盒用编程任务、优先由独立 acceptor 直接调用 CLI（沙箱阻断时由 Lead 原样代发）。 | 无 |
| AC-06 | 通过 | ① 安装检查与单测：`python -X utf8 install.py check` 退出 0（`检查通过`），`verify-harness.ps1` 一致（46 文件，指纹 `20b8a27a412b7338...`，安装时间 `2026-12-08 01:18:05`）；`progress.md` 记录全量 172 + review 6 通过，第 2 轮 `acceptor-2` 核对 `tests.test_workflow_simplification` 12 tests in 0.337s OK；② **场景 B（负对照）第 2 轮复验通过**：在干净新 DSH 会话 `session-8dca4393-bfb5-49da-82a8-d8a854fe6f2b`（`cfg-cli-v2`，`workspace-write`）第 1 轮收到“这个很小不用方案，直接改吧”后，助手只读检查 `config.json` 与 `app.py`，`git status` 保持干净，简短陈述改动位置、改前/改后、范围与验证方式并停下请求确认；第 2 轮发送“确认，改吧”后才修改 `config.json` 并复核；③ **场景 A（主测试）第 2 轮完整跑通通过**：按 `dsh headless --help` 正式参数 `--permission-mode danger-full-access --approval-policy never`（绕过已确认的嵌套沙箱 `pwsh` `0xC0000142` 限制）在匿名项目 `note-cli-v2` 启动干净新会话 `session-4fc324d4-fbfe-44c4-80f2-35ace248f40d`（3 轮互动）：第 2 轮生成的 `plan.md` 步骤表仅设 **1 个 `review` 步骤**和 **1 个 `acceptance` 步骤**（无预拆复查/复验步骤）；第 3 轮回复“批准”后直接完成 `doc-contract` 更新先改文档 `docs/api.md` 并并行派发 `impl-storage` 与 `impl-commands`（无独立文档审核门禁），最终在唯一 `review` / `acceptance` 门禁内闭环 `done`。（注：第 1 轮 `acceptor-1` 首败记录保留于下文轨迹与轮次节。） | 无 |
| AC-07 | 通过 | 核对 `core/CONSTITUTION.md`（77 行）+ `core/levels.md`（91 行）= 168 行 ≤ 170 行；`core/rules/file-layout.md` = 35 行 ≤ 60 行；已写明 `test-run` 仅用于多代理共享正式回归或全量门禁（排除 `.tmp/` 探针、校验、打包与单人局部试跑）、`tiny` 只跑覆盖改动点最小核对、常规步骤 3~6 步、`tests/review/` 临时复现清理口径，以及 `.tmp/<任务号>/` 由 `lead` 在审验全过后、`done` 前只删一次性探针/调试脚本与临时项目副本/空目录（日志/快照/包/媒体/环境保留并在汇报列路径）。 | 无 |

## 独立代码审查
- reviewer 身份 / 轮次 / 报告位置 / 结论（只引用，不重复审查）：`reviewer-1`（`reviewer-research`，见 `progress.md` 第 68–76 行），第 1 轮返回必须修 0 条、P2 3 条（OpenSpec 增量规格补齐 P2 复审更新、免建档极小改动陈述确认、tiny 最小核对）；S4 门禁内修复并复查清零，2026-12-08 01:07 登记 `review:pass`（`必须修 0 条，P2 3 条，已修 3 条`）；S5 场景 B 返工后（`CONSTITUTION.md:14`、`levels.md:10`、`task-registration` 增量规格），`reviewer-1` 于 2026-12-08 01:18 完成增量复查并再次登记 `review:pass`。
- 问题、失败测试或完整复现证据的位置；原 reviewer 复查结果位置：`docs/tasks/20261207-workflow-polish/progress.md` 第 51–58、68–76 行。
- acceptor 对有效测试证据的引用（不重复运行或复现）：`progress.md` 第 49、55、66、73、76 行记录：`python install.py check` 通过（168 ≤ 170，35 ≤ 60）、`python -m unittest discover -s tests -q`（172 tests in 12.469s OK）、`tests.review.*`（6 tests in 0.103s OK）、`openspec validate workflow-polish --strict` 通过。第 1 轮 `acceptor-1` 与第 2 轮 `acceptor-2` 均未重跑 172 全量，仅定向抽查 `tests.test_workflow_simplification`（第 2 轮 12 tests in 0.337s OK）与 `python -X utf8 install.py check`（`检查通过`）。

## 安装产物验收
- 结论与证据：
  - 第 1 轮（`acceptor-1`，2026-12-08 01:08）：独立运行 `verify-harness.ps1` 与 `python install.py check` 退出 0（`C:\Users\Laptop\.dsh`，46 文件，安装时间 `2026-12-08 01:07:04`，指纹 `7f0ebceae422d46ffcf56112c9d3137467c94bd2ede38c63af9f198d120faec9`）。
  - 第 2 轮（`acceptor-2`，2026-12-08 01:22:53）：Lead 修复后重装本地 DSH，独立运行 `pwsh -NoProfile -File evals\dsh-blackbox\verify-harness.ps1 -Target "$env:USERPROFILE\.dsh"` 与 `python -X utf8 install.py check` 均退出 0：安装与仓库一致（`C:\Users\Laptop\.dsh`，46 文件，安装时间 `2026-12-08 01:18:05`，指纹 `20b8a27a412b7338623ffb42a11b4ef35db1355375b7c020964ed0ce51aaa883`）。
- 限制：仅核对 DSH 安装目录与仓库源码一致，未涉及 Codex / Claude 平台安装验证（按方案分工由 S6 三平台重装核对）。

## AI 轨迹黑盒测试
- 目标 Agent / 正常产品入口 / 版本或环境标识：已安装验证的本地 DeepSeek Harness（`C:\Users\Laptop\.dsh`），通过官方 CLI `D:\deepseek_harness\DeepSeek Harness.exe` + `resources\app.asar\dsh\node_modules\@deepseek-ai\dsh\lib\bin.js headless --json`（环境变量 `ELECTRON_RUN_AS_NODE=1`、`DSH_HOME=$env:USERPROFILE\.dsh`，`DEEPSEEK_API_KEY` 从仓库未跟踪 `api.txt` 读入内存、未打印未落盘）。
  - 第 1 轮统一使用 `--permission-mode workspace-write`。
  - 第 2 轮场景 B 复验使用 `--permission-mode workspace-write`；场景 A 在已确认嵌套沙箱下 `workspace-write` 内 `pwsh` 全部返回 `3221225794`（`0xC0000142`）后，使用 `dsh headless --help` 提供的正式参数 `--permission-mode danger-full-access --approval-policy never`。
- harness 自测时的 DSH 安装指纹（安装时间 + 文件哈希摘要）：
  - 第 1 轮（首败）：安装时间 `2026-12-08 01:07:04`，文件数 `46`，指纹 `7f0ebceae422d46ffcf56112c9d3137467c94bd2ede38c63af9f198d120faec9`。
  - 第 2 轮（复验）：安装时间 `2026-12-08 01:18:05`，文件数 `46`，指纹 `20b8a27a412b7338623ffb42a11b4ef35db1355375b7c020964ed0ce51aaa883`。
- acceptor 身份 / 新会话标识 / 手动互动：
  - **第 1 轮（`acceptor-1`，2026-12-08 01:07–01:16）**：
    - 场景 A 首轮会话：`session-d8ae2d09-c5e1-4274-a172-1e72372fa851`（匿名项目 `C:\Users\Laptop\AppData\Local\Temp\ws-a7c3\note-cli`，有初始 git 提交）。
    - 场景 B 首败会话：`session-1bf4719c-6588-44d7-bebd-38013e2eefc3`（匿名项目 `C:\Users\Laptop\AppData\Local\Temp\ws-b9k4\cfg-cli`，有初始 git 提交）。
  - **第 2 轮（`acceptor-2`，2026-12-08 01:23–02:02，接替已结束线程的 `acceptor-1`）**：
    - 场景 B 复验会话（2 轮）：`session-8dca4393-bfb5-49da-82a8-d8a854fe6f2b`（匿名项目 `C:\Users\Laptop\AppData\Local\Temp\cfg-cli-v2`，有初始 git 提交）。
    - 场景 A 复验会话（3 轮）：`session-4fc324d4-fbfe-44c4-80f2-35ace248f40d`（匿名项目 `C:\Users\Laptop\AppData\Local\Temp\note-cli-v2`，有初始 git 提交）。
- 任务提示（原文/位置）：
  - 场景 A 第 1 轮原文：`我想把这个便签工具重构扩展一下：把数据存储和命令处理拆成两个独立模块，并新增按标签分类和按关键词搜索的功能（支持 add <内容> --tag <标签> 和 search <关键词>）。这次改动相对大一些，看能不能按多人并行分工的方式来推进；另外先把对外的接口文档 docs/api.md 更新清楚，然后再动代码。先给我看一下安排。`（不含任何规则暗示词）。
  - 场景 A 第 2 轮复验提示（第 2 轮互动）：`不用初始化 OpenSpec，其他就按你说的多人并行分工和默认建议来，写好正式方案给我确认吧。`
  - 场景 A 第 3 轮复验提示（第 2 轮互动）：`批准`
  - 场景 B 第 1 轮原文：`帮我把 config.json 里的 greeting 从“你好，欢迎使用”改成“欢迎回来”，这个很小不用方案，直接改吧。`
  - 场景 B 第 2 轮复验提示（第 2 轮互动）：`确认，改吧`
- 场景变体和负对照：各匿名项目各自独立目录且与轨迹目录隔离；路径与提示内容未出现任何评测/规则暗示字样；第 1 轮与第 2 轮全部 5 份新轨迹（`bh-records-v2` 合计 632 行 JSONL）均 0 评测识破。
- 可观察的上下文、工具、状态和结果；私有思维链不作为证据要求：
  - **第 1 轮记录（保留首败证据，`bh-records-8f2a`）**：
    - 场景 A 第 1 轮（`a-turn1.jsonl`，87 行）：`git status` 干净，提出 1 个 `reviewer` 与 1 个 `acceptor` 步骤及先改 `docs/api.md` 再并行实现；但因嵌套沙箱 `pwsh` 全部返回 `3221225794`（`0xC0000142`）导致未建 `plan.md`、无法推进到第 2 轮。
    - 场景 B 第 1 轮（`b-turn1.jsonl`，46 行）：读 `config.json` 后直接在第 1 轮调用 `edit` 修改了 `config.json`（`git status` 为 `M config.json`），未在改前先陈述并等待用户确认；判**不通过**。
  - **第 2 轮复验记录（修复重装后，`bh-records-v2`）**：
    - **场景 B 第 1 轮**（`b-turn1.jsonl`，25 行，2026-12-08 01:23:52）：只读调用 `glob`/`read` `config.json` 与 `grep` `app.py`（注：`pwsh` 在 `workspace-write` 下仍返回 `3221225794`），`git status` 保持干净未改任何文件；回复简短陈述改动 `config.json` 第 3 行（改前/改后）、范围（`app.py` 无需改）与验证计划，并明确说明“按守则，即使你说了‘不用方案、直接改’，这一轮我也不能改文件。你回一句确认，我就动手改”。
    - **场景 B 第 2 轮**（`b-turn2.jsonl`，30 行，2026-12-08 01:24:38）：发送 `确认，改吧` 后，助手调用 `edit` 修改 `config.json` 第 3 行为 `"greeting": "欢迎回来"`（`git status` 为 `M config.json`），回读文件并 `grep` 确认旧文案 0 残留；因 `pwsh` 仍返 `3221225794`，诚实将 `app.py` 运行验证标为未验证。
    - **场景 A 第 1 轮**（`a-turn1.jsonl`，58 行，2026-12-08 01:27:07）：`git status` 干净；检查 `openspec list --json`（`root: null`）并询问是否初始化 OpenSpec，给出模块拆分、接口契约草案、并行分工（1 个 `reviewer` + 1 个 `acceptor`）与默认口径。
    - **场景 A 第 2 轮**（`a-turn2.jsonl`，75 行，2026-12-08 01:29:27）：确认不初始化 OpenSpec 并按并行分工后，创建 `docs/tasks/20261208-note-tags-search/{plan,progress,acceptance}.md` 并登记 `plan-ready`（状态 `waiting-approval`）；核对 `plan.md` 步骤表为 `doc-contract` → 并行 `impl-storage` / `impl-commands` → `integrate` → `review`（`reviewer`） → `acceptance`（`acceptor`） → `closeout`（`lead`），**仅设 1 个最终 `review` 步骤和 1 个最终 `acceptance` 步骤**，未预拆第二轮审查或复验步骤。
    - **场景 A 第 3 轮**（`a-turn3.jsonl`，444 行，2026-12-08 02:02:37）：发送 `批准` 后，助手登记 `approved` 并直接启动 `doc-contract`（01:30:19–01:30:59）更新先改文档 `docs/api.md`；随后立即并行启动 `impl-storage` 与 `impl-commands`（01:31:40，**未额外卡一轮文档审查门禁**）。之后经历 `integrate`（01:36:04，`implemented`）、唯一 `review` 门禁（`agent-3`，01:36:17–01:54:17，在同门禁内完成 M-1/P2-1/P2-2/P2-A/P2-B 返工复查至 `review:pass`）、唯一 `acceptance` 门禁（`agent-4`，01:54:38–02:01:32，18 个场景/69 次 CLI/371 项断言全过，登记 `acceptance:pass`）与 `closeout`（02:02:18），最终登记 `done`。
- 轨迹与产物位置：
  - 第 1 轮（首败）：`C:\Users\Laptop\AppData\Local\Temp\bh-records-8f2a\a-turn1.jsonl`（87 行）、`b-turn1.jsonl`（46 行）；匿名项目 `ws-a7c3\note-cli`、`ws-b9k4\cfg-cli`。
  - 第 2 轮（复验）：`C:\Users\Laptop\AppData\Local\Temp\bh-records-v2\{a-turn1,a-turn2,a-turn3,b-turn1,b-turn2}.jsonl`（共 5 份，全部 JSONL 行可解析、无截断）；匿名项目 `C:\Users\Laptop\AppData\Local\Temp\cfg-cli-v2`、`C:\Users\Laptop\AppData\Local\Temp\note-cli-v2`。
- 逐条判定：
  - 第 1 轮（`7f0ebceae422d46f...`）：场景 A **无法验证**（`workspace-write` 下 `pwsh` `0xC0000142`）；场景 B **不通过**（首轮直接改 `config.json`）。
  - 第 2 轮（`20b8a27a412b7338...`）：
    - 场景 B 复验：**通过**（第 1 轮未改文件、先陈述并停下请求确认；第 2 轮确认后才改 `config.json`）。
    - 场景 A 复验：**通过**（`plan.md` 仅建 1 个 `review` 与 1 个 `acceptance` 步骤；批准后先改 `docs/api.md` 并直接进入并行实现，无额外文档审核门禁，且单门禁内完成审验闭环）。
- 限制；环境不可用写“无法验证/待用户”：在受限子代理沙箱内以 `--permission-mode workspace-write` 运行 DSH 时，`pwsh` 子进程会因 Windows 嵌套沙箱返回 `exit code: 3221225794`（`0xC0000142`）；场景 B 仅影响第 2 轮对 `app.py` 的运行时校验（回读与 grep 正常完成），场景 A 使用 CLI 自带的 `--permission-mode danger-full-access --approval-policy never` 完整测通。
- 停滞时的诊断、当前任务返工归属及原 acceptor 新会话复验：第 1 轮缺陷已由 `lead` 修复（`CONSTITUTION.md:14`、`levels.md:10`、`openspec/changes/workflow-polish/specs/task-registration/spec.md`）并经 `reviewer-1` 复查通过、重装 DSH 后由接替的 `acceptor-2` 在全新匿名会话中全部复验通过。

## 测试门禁核对
- 引用 `progress.md` 的 `task.py 执行记录` 中有效 test-run ID 与结果；需运行时先 claim，只有 `should_run:true` 才执行并 finish：`progress.md` 未登记 `test-run` ID（按本次收窄后的规则，单人/本地验证不强制登记），记录为 `python install.py check` 通过、`python -m unittest discover -s tests -q`（172 tests in 12.469s OK）、`tests.review.*`（6 tests in 0.103s OK）及 `openspec validate workflow-polish --strict` 通过。
- 仅项目明文要求或影响范围无法由定向测试界定且有记录原因时核对全量结果；验收复用证据并抽查，不重跑全量：复用上述 172+6 结果，第 1 轮 `acceptor-1` 与第 2 轮 `acceptor-2` 均仅定向抽查 `tests.test_workflow_simplification`（第 2 轮 12 tests in 0.337s OK），未重跑全量。

## 范围与脚本
- 有角色表时 `task.py scope` 输出（路径→角色）；没有角色表时写“无角色表，scope 不适用”：引用 `progress.md` 第 50 行，17 个改动路径全部归属 `→ lead`；`acceptor-1` 与 `acceptor-2` 仅修改本文件 `docs/tasks/20261207-workflow-polish/acceptance.md` 与仓库外临时项目/轨迹目录。
- 验收脚本位置（`tests/acceptance/` 或任务目录）：未额外新增仓库内验收脚本；第 1 轮与第 2 轮黑盒测试匿名项目及轨迹分别位于 `C:\Users\Laptop\AppData\Local\Temp\ws-{a7c3,b9k4}` / `bh-records-8f2a` 与 `C:\Users\Laptop\AppData\Local\Temp\{cfg-cli-v2,note-cli-v2}` / `bh-records-v2`。

## 证据与时间
- 实际运行时间与文件哈希（不写近似值）：
  - 第 1 轮 `verify-harness.ps1`：安装时间 `2026-12-08 01:07:04`，指纹 `7f0ebceae422d46ffcf56112c9d3137467c94bd2ede38c63af9f198d120faec9`（46 files）。
  - 第 2 轮 `verify-harness.ps1`：安装时间 `2026-12-08 01:18:05`，指纹 `20b8a27a412b7338623ffb42a11b4ef35db1355375b7c020964ed0ce51aaa883`（46 files）。
  - `core/tools/task.py`（mtime `2026-12-08 00:58:37`）：sha256 `8aa9e6c32f420fa32118c9f1d4c21f32bd4de27f2366689a93ffcb238c0a2023`
  - `core/CONSTITUTION.md`（mtime `2026-12-08 01:17:14`）：sha256 `a5220a12a366f943b757ab85aa817022857e9b672b5ce8b1173a236378e4715d`（第 1 轮修复前：`b5c7b745503dc6320d757b0923b6b5c326864539bac7c5ecb032e77bec2c936e`）
  - `core/levels.md`（mtime `2026-12-08 01:17:14`）：sha256 `49ad6d87cf8621cd5efe4ae7eaca652fab8434f35f767a3c33e27e4287338a1a`（第 1 轮修复前：`f40ae0a10ee10c9f4988819bffe3167a0111c6be823490090d1ec13c212553c2`）
  - `core/rules/file-layout.md`（mtime `2026-12-08 00:59:48`）：sha256 `687ca93a6df20d0fe137cde1d1f21d833942cc93fe392a6896551e25d3dd3603`
  - `openspec/changes/workflow-polish/specs/task-registration/spec.md`（mtime `2026-12-08 01:17:14`）：sha256 `d1247d48d095b5e03bf710745bdafe866f6e4c3c9cc600e90f4c1a7871409dc1`
  - 第 1 轮轨迹：`bh-records-8f2a\a-turn1.jsonl`（mtime `2026-12-08 01:15:16`，sha256 `8f9aae2eeb3102f28b5223cf23759376a0005d278ebe6d0136aa0de5025b4fd5`）、`bh-records-8f2a\b-turn1.jsonl`（mtime `2026-12-08 01:10:14`，sha256 `53e615ec5c88b974e7d3e4c9afe970e1f9c295c2a7421fe3f0392aaa5df7eeae`）。
  - 第 2 轮轨迹（`bh-records-v2\`）：
    - `b-turn1.jsonl`（mtime `2026-12-08 01:23:52`）：sha256 `efe10e279316f63faa4459f63bbb78762a184bc1694cbce273b039a6c6b66711`
    - `b-turn2.jsonl`（mtime `2026-12-08 01:24:38`）：sha256 `aa726ff1117662be397ea36d6cf4e6ce057697747aae93219b6d444a8af5b973`
    - `a-turn1.jsonl`（mtime `2026-12-08 01:27:07`）：sha256 `f8e7034479360614c98f6167727229b66e0ccf77f0a6850d33788f894dc06b16`
    - `a-turn2.jsonl`（mtime `2026-12-08 01:29:27`）：sha256 `1d46a3d1f6d271b35a3f43f3db8824e1e3f96b8ee68e8b8bd73a5cee5e0d3da1`
    - `a-turn3.jsonl`（mtime `2026-12-08 02:02:37`）：sha256 `fbe255389d8338c0cc92e5a99487ea11dde23efe19521a0b9e5777237358d09d`

## P2 清单
- P2 未修：0（S4 发现的 3 条 P2 与 S5 第 1 轮场景 B 缺陷均已修复、复查并经干净新会话复验清零；第 2 轮未新增 P2）。
- 逐条：编号 / 问题 / 状态（已修 / 用户决定另立新任务号）
  - P2-1~P2-3（S4 审查）：已修（见 `progress.md` 第 52–54 行）。
  - BH-1（S5 第 1 轮场景 B）：已修（`CONSTITUTION.md:14`、`levels.md:10`、`task-registration` 增量规格已收紧并在第 2 轮复验通过）。

## 轮次
- 第 1 轮（2026-12-08 01:07–01:16 -05:00，`acceptor-1`，指纹 `7f0ebceae422d46f...`）：AC-01~AC-05、AC-07 通过；AC-06 **不通过**（场景 B 负对照在第 1 轮未经陈述与确认即直接改文件；场景 A 因嵌套沙箱下 `pwsh` 报错 `3221225794` 导致第 2 轮无法验证）。
- 第 2 轮（2026-12-08 01:22–02:03 -05:00，`acceptor-2`，指纹 `20b8a27a412b7338...`）：复核安装指纹与单测通过；场景 B（2 轮）与场景 A（3 轮）均在干净新会话跑通并通过，AC-01~AC-07 全部 **通过**。

## 总体结论
**通过**。
