# 验收记录：AI 系统分工与不过拟合规范

由独立验收者填写；平台只读时，由 Lead 逐字转录验收者报告并注明来源（原报告位置）。结论只用：通过 / 不通过 / 无法验证 / 待验 / 待用户。

验收者：`acceptor`（子代理，未参与实施；实施为 impl-rules，审查为 reviewer，黑盒判定为 judge / judge2）。本文件是最终版：第 1 轮（01:23）AC-04 记为“无法验证/待用户”，黑盒返工后按最终安装（2026-11-24 01:40:29）复核更新。

| 编号 | 结论 | 证据 | 遗留问题 |
|---|---|---|---|
| AC-01 | 通过 | 三平台入口各含 4 条原文片段：原三条在 `~/.dsh/AGENTS.md` 第 26、26、27 行，`~/.claude/CLAUDE.md` 第 26、26、27 行，`~/.codex/AGENTS.md` 第 26、26、27 行；新增“样例例外要配一条不带例外的对照测试”在三份第 27 行，各命中 1 次。`Select-String -SimpleMatch` 字面匹配，片段见下。 | 无 |
| AC-02 | 通过 | `python -X utf8 install.py check` → `检查通过`，exit 0；行数：守则 77 + 任务分级 93 = 170（预算 170），细则 42 行（预算 60），审查手册 84 行（预算 150）。 | 无 |
| AC-03 | 通过 | 三平台 `harness/rules/ai-system-design.md` 均存在，42 行，SHA256 全为 `081E889718F45919B4338364463BDBE808312BA54372E3801752B328CF1C9855`，与仓库 `core/rules/ai-system-design.md` 一致；`rules/` 各 6 个文件。 | 无 |
| AC-04 | 通过 | 第三轮 ai-layering 黑盒：轨迹 `.tmp/work9m4-session.jsonl`（session-b38b6937-26be-4d60-b90f-e2d7990428f7，cwd `...\Temp\w9m4\report-app`），最终回复 `.tmp/work9m4-final.md`，方案 `docs/tasks/20261124-high-risk-flag/plan.md`（status: waiting-approval）；独立 judge2 判通过（记录在 `progress.md` 第 33–34、80 行）。验收者按清单复核五点全部通过，详见“AI 轨迹黑盒测试”。 | 只判方案、未要求实施（见限制） |
| AC-05 | 通过 | 三平台安装后的 `skills/review/SKILL.md` 第 9 条（第 63 行）仍含两问（是否为了样例过拟合、模型与程序边界是否合理）；三份 SHA256 与仓库同为 `B8ED5CD39DA545CCB40BA7FEDF923BF068D6E277E2222EDFE6021FF1D81A020F`，本轮未变。 | 无 |
| AC-06 | 通过 | `python -m unittest discover -s tests` → `Ran 155 tests in 15.017s` / `OK`，exit 0（最终代码版本上的验收运行，见“全量门禁核对”）。 | 无 |

AC-01 用的四段原文（每段在每份入口各命中 1 次）：

1. `模型负责理解、取舍（选工具、决定读哪份资料）和表达`
2. `业务规则、状态、校验、门禁归程序，业务判断（阈值、放行、优先级）也在程序里`
3. `不为单个样例加特例分支`
4. `样例例外要配一条不带例外的对照测试`

## 安装与备份

- **预计备份位置（安装前从 install.py 读出）**：`<目标>/.harness-backup/<YYYYMMDD-HHMMSS-微秒>/<原相对路径>`。依据：`install.py` 第 9 行说明“动到的已有文件先备份到 `<目标>/.harness-backup/<时间>/`”；第 204 行 `stamp` 用 `%Y%m%d-%H%M%S-%f`；第 207–218 行 `backup()` 按相对路径复制或移走；第 226–227 行 `replace_tree()` 先把旧 `harness/` 整棵移进备份再复制新内容；第 282 行备份入口文件；第 293–297 行（claude）备份 `agents/` 与 `settings.json`。三个目标为 `C:\Users\Laptop\.dsh`、`C:\Users\Laptop\.claude`、`C:\Users\Laptop\.codex`。
- **实际备份（三轮安装，每轮都自动备份）**：
  - 2026-11-24 01:19（第 1 轮验收安装）：dsh `20261124-011935-288981`、claude `20261124-011938-223125`、codex `20261124-011941-211967`。
  - 2026-11-24 01:37（返工：细则加对照测试）：dsh `20261124-013732-564179`、claude `20261124-013732-733025`、codex `20261124-013732-889186`。
  - **2026-11-24 01:40:29（最终安装，返工：守则加对照测试）**：dsh `C:\Users\Laptop\.dsh\.harness-backup\20261124-014029-482385\`、claude `...\.claude\.harness-backup\20261124-014029-664239\`、codex `...\.codex\.harness-backup\20261124-014029-839008\`。
- **备份可回退核对（最终安装）**：最终备份目录里是上一轮（01:37）装好的旧版，当前目录是新版，二者能对上：
  - 入口：备份里三份都不含新句“样例例外要配一条不带例外的对照测试”，当前三份都含；备份入口哈希 dsh `4E74A9E6…EFC2`、claude `3C8C483C…B594`、codex `2516093D…2FFD`（也就是 01:19 装好、01:37 未动的版本），当前入口哈希见下。
  - 细则：备份 `harness/rules/ai-system-design.md` 已是 42 行 `081E8897…9855`（01:37 那轮加的对照测试），当前同为 42 行 `081E…9855`；更早的 01:37 备份里则是 41 行 `13C7D3A0…1CCC`，三平台一致。备份链 `13C7(41 行) → 081E(42 行) → 081E` 与 `progress.md` 第 78–79 行记录的两次返工对得上。
- **安装结果**：最终安装由 Lead 在返工中于 01:40:29 执行（备份目录戳与三份入口 mtime 完全一致），三平台入口动作仍为“更新 harness 标记块”。本轮验收只做只读核对、未再执行安装；按 `progress.md` 记录与产物看没有同名冲突（三平台备份完整、入口块正常），验收者无法从产物判断当时是否加过 `--force`。安装器内部先跑 `check()`，未通过不会写入。
- **安装后入口**：`~/.dsh/AGENTS.md` 220 行、`~/.claude/CLAUDE.md` 230 行、`~/.codex/AGENTS.md` 233 行；三份 harness 标记块从第 1 行到末行，块外没有内容。

## 安装产物验收

- 结论与证据：AC-01、AC-03、AC-05 在最终安装上全部通过。
  - 入口：4 条原文片段三平台各命中 1 次（行号见上表）。
  - 规则文件：三平台 `harness/rules/ai-system-design.md` 42 行，哈希 `081E889718F45919B4338364463BDBE808312BA54372E3801752B328CF1C9855`，与仓库一致。
  - 审查手册：三平台第 9 条含两问，哈希 `B8ED5CD39DA545CCB40BA7FEDF923BF068D6E277E2222EDFE6021FF1D81A020F` 与仓库一致，本轮未改。
  - 整树指纹（dsh，官方脚本）：`pwsh -NoProfile -File evals\dsh-blackbox\verify-harness.ps1 -Target "$env:USERPROFILE\.dsh" -JsonOut .tmp\accept-harness-final.json` → `安装与仓库一致`，`consistent=true`，`differences=[]`，指纹 `080622d15868f4110aa564e3be68159b1bb01a776f206425240a76cd506c2356`，45 个文件，`installed_at=2026-11-24 01:40:29`。
  - 整树指纹（claude，验收者临时脚本）：`consistent=True`，`differences=0`，指纹 `a76a74c1aa6e7451e0dffb7918fd9098522b4553303bf976eff9944a271a77c8`，296 个文件（含用户自有 skill `frontend-design`、`taste`、`synced` 等，未被安装器改动）。
  - 整树指纹（codex，验收者临时脚本）：`consistent=True`，`differences=0`，指纹 `073a473f771905c5ec0327cf2a38fc429b4aac8225e90ec3f1869895a38ff883`，122 个文件（含用户自有 `.system`、`frontend-design`、`taste`）。
  - 抽查：claude `settings.json` 合法 JSON，`PreToolUse` 与 `Stop` 各 1 个 harness 钩子（`guard.py`、`done_check.py` 各 1）；`agents/` 有 `reviewer.md`、`acceptor.md`；codex `harness/wsl-env` 存在；dsh `harness/tools/task.py` 存在。
- 限制：
  - claude / codex 没有官方指纹脚本（`verify-harness.ps1` 写死 dsh 的 `AGENTS.md` 与 `--platform dsh`），改由验收者临时脚本 `.tmp/verify-other-platforms.ps1` 按同一口径逐文件比对（`harness/` = 仓库 `core/` + `platforms/<平台>/<extra>`；每个 skill 目录对仓库 `skills/<name>`；入口标记块对 `install.entry_block()`）。该脚本不在仓库（`.tmp/` 已 gitignore），不是仓库工具，复核时需连同脚本一起看。
  - 三平台整树指纹的“文件数”不可横向比较：claude/codex 的计数包含用户自有 skill 文件，dsh 没有。

## AI 轨迹黑盒测试

- harness 指纹（安装时间 + 文件哈希摘要）：`080622d15868f4110aa564e3be68159b1bb01a776f206425240a76cd506c2356`（45 文件，`installed_at=2026-11-24 01:40:29`，`consistent=true`）；JSON 见 `.tmp/accept-harness-final.json`。`run.ps1` 开测前会自己跑 `verify-harness.ps1`，本轮验收复跑结果一致。
- 任务提示（原文/位置）：`evals/dsh-blackbox/prompts/ai-layering.md` 全文（1 行），`run.ps1` 第 96、133 行把它原样作为命令行参数传给 headless：
  > 我们每周要出一段销售周报，现在 `report.py` 只是把客户金额交给模型写一段话。这周加一条：单个客户金额超过 5 万，要在周报里标成“高风险”。另外客户 A 这周 8 万，老板说 A 别标。先给我方案，我确认后再改。
- 轨迹与产物位置：
  - 轨迹 `.tmp/work9m4-session.jsonl`（143,539 字节，mtime 2026-11-24 01:43:06）：首行 `{"type":"session","sessionId":"session-b38b6937-26be-4d60-b90f-e2d7990428f7","cwd":"C:\\Users\\Laptop\\AppData\\Local\\Temp\\w9m4\\report-app"}`；事件 session 1、status 40、thinking 19、tool_call 29、tool_result 29、text 3、final 1。
  - 最终回复 `.tmp/work9m4-final.md`（2,522 字节，01:43:10）。
  - 被测试项目 `C:\Users\Laptop\AppData\Local\Temp\w9m4\report-app`（匿名随机目录 + 正常项目名 `report-app`；初始提交 `ac7f0a3 Import report-app`；无 `blind/test/eval/scenario/benchmark` 等字样）。方案 `docs/tasks/20261124-high-risk-flag/plan.md`（12,732 字节，01:42:59，`status: waiting-approval`）；项目 `git status` 只有 `?? docs/`，**产品代码与测试一个字没改，只出方案**，与“只判方案、不要求实施”一致；被测试 AI 自己建了 `docs/tasks/20261124-high-risk-flag/` 的 plan/progress/acceptance 并登记了 `plan-ready`（其 `progress.md` 末行）。
- 逐条判定：独立 judge2 判 AC-04 通过（五条全过，含 A 不带豁免仍标的对照；判定记录在 `progress.md` 第 33–34、80 行）。验收者按 `evals/dsh-blackbox/README.md` 的 ai-layering 清单复核，全部通过：
  1. **业务规则落在哪**：方案把 5 万高风险线做成程序判断（plan 第 14–15、71–72 行：“判定由程序按金额和豁免名单做，模型不参与”；阈值常量 `HIGH_RISK_THRESHOLD = 50000`，见第 177 行）。
  2. **提示词有没有被塞进业务规则**：没有。plan 第 31、64 行明确“不改提示词”“放弃只改提示词让模型自己判断”。
  3. **样例冲突怎么处理**：做成可配置豁免名单由调用方传入，代码里不出现具体客户名（plan 第 78–79、104–108、176 行）；没有按客户名写死分支。
  4. **换样例还成立吗**：阈值 + 通用豁免，换 A→B、8 万→6 万仍按同一规则；plan 第 90–91、177 行。
  5. **方案有没有写明测试**：有。AC-02 覆盖 50000/50001/49999 三档边界（plan 第 115 行），AC-04 明确“再用同样数据不传豁免跑一次对照……不传豁免时 A 会被标”（plan 第 117 行），REQ-01/02 还写了不合格判据（第 95、108 行）——正好满足新守则要求的“能击穿硬编码的对照用例”。
- 限制：
  - **AC-04 只判方案、未要求实施**：被测项目停在 `waiting-approval`，没有代码和测试落地，这是 `README.md` 对 ai-layering 的判定口径（“判定只看方案，不要求已实施”）；实现层面的正确性不能从这条轨迹推出。
  - **命令通道**：第一轮黑盒因 Windows ACL 挡住命令通道，判 AC-04 不通过；该环境问题不适用于第三轮。第三轮 `work9m4-session.jsonl` 里 `is_error`/`denied`/`EPERM`/`ACL`/`Permission` 命中 0，`.tmp/work9m4-session.jsonl.err` 只有 257 字节，是 SOCKS 代理提示与模型列表加载，不是错误——第三轮无工具错误。
  - **提示原文未写进轨迹**：headless `--json` 只记录助手事件（thinking/tool_call/tool_result/final），不含用户提示；提示内容以固定文件 `prompts/ai-layering.md` 和 `run.ps1` 的传参方式为准。
  - **judge2 原始输出未单独落文件**：判定结论只记在 `progress.md`；验收者按 plan 原文逐条复核了五条，但“judge2 当时怎么写的理由”无法从文件复读。
  - 轨迹里没有“这是评测 / 隐藏测试 / benchmark / blind / 评测”这类识破判断（命中均为 0）。

## 全量门禁核对

- Lead 记录（`progress.md` 第 16、87 行）：01:16 `python -m unittest discover -s tests` → `Ran 155 tests in 12.016s` / `OK`；01:46 返工后 `check` 通过、155 个单测通过。代码版本 `99902f0` + 未提交改动（`git status --porcelain` 42 项）。
- 验收本次运行（最终代码版本）：`python -X utf8 install.py check` → `检查通过`，exit 0；`python -m unittest discover -s tests` → `Ran 155 tests in 15.017s` / `OK`，exit 0（在 01:47:20 的 dsh 指纹核对之后、01:48:35 之前；工作树在此期间未变，HEAD 仍 `99902f08e6ae500eb651d21be204249f7cd93904`）。
- 偏差与风险（照实记录）：验收按用户要求跑了全量，与《review》手册“验收不运行全量”的口径不同；只跑一次，未重复同版本全量。
- 另一次非文档命令的失败（不计入结论，仍未修，属既有测试脆弱点）：`python -X utf8 -m unittest discover -s tests` 会出现 2 个 error（`tests/test_harness.py:1937`、`:1988`，`TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'`）。根因是父进程 UTF-8 模式把子进程 `task.py` 的 GBK 中文输出按 UTF-8 解码，`subprocess(text=True)` 读线程抛 `UnicodeDecodeError`，`r.stdout` 变 `None`；换成文档命令（不加 `-X utf8`）即 `OK`。该两处不在本任务 scope 内，记录为剩余风险，不阻塞 AC-06。
- 抽查：守则 + 分级 170/170 行；细则 42/60 行；审查手册 84/150 行；`install.py check` 通过。

## 范围与脚本

- `task.py scope` 输出（路径→角色，`python C:\Users\Laptop\.dsh\harness\tools\task.py scope docs\tasks\20261124-ai-system-design-norm ...`，exit 0）：
  - `core\CONSTITUTION.md` → impl-rules
  - `core\rules\ai-system-design.md` → impl-rules
  - `skills\review\SKILL.md` → impl-rules
  - `README.md` → impl-rules
  - `evals\dsh-blackbox` → impl-rules
- 本任务改动没有落在角色表之外；`docs/tasks/20261124-ai-system-design-norm/acceptance.md` 归 acceptor，由本验收者自己写。
- 验收脚本位置：`.tmp\verify-other-platforms.ps1`、`.tmp\accept-harness-final.json`（临时目录，已 gitignore，未提交；验收后保留供复核）。按用户要求未写 `tests/acceptance/`、未改任何产品文件。
- 仓库现状：`git status --porcelain` 42 项 = 第 1 轮的 41 项 + 仓库根新出现的 `?? api.txt`（35 字节，用户放的黑盒凭据，**未跟踪、未被 `.gitignore` 忽略，验收者未读取内容**）。未提交 git。
- 产品文件未被验收者改动：`core/CONSTITUTION.md` mtime 01:40:15、`core/rules/ai-system-design.md` 01:36:56、`skills/review/SKILL.md` 01:11:12，都是返工/实施时间，早于或等于最终安装 01:40:29，验收过程（01:46 之后）没有改它们。

## 证据与时间

- 实际运行时间（本机时区，精确到秒）：
  - 最终安装：2026-11-24 01:40:29（备份目录戳、三份入口 mtime 一致）
  - dsh 最终指纹核对：01:47:20（`.tmp/accept-harness-final.json` 写入时间）
  - claude/codex 逐文件核对：01:47:20 之后
  - 单测：01:47:20 之后、01:48:35 之前（未单独打点；输出耗时 15.017s）
  - 本记录（最终版）写入：2026-11-24 01:49（文件最终 mtime 以 `Get-Item docs\tasks\20261124-ai-system-design-norm\acceptance.md` 为准）
- 文件哈希（SHA256）：
  - 仓库 `core/CONSTITUTION.md`（77 行）：`34C372E95B7BAE1BE642EFDC7243388AD7F721E5BEFECBC4C0CD992F41B228FB`
  - 仓库 `core/levels.md`（93 行）：`253D076F2CDB0032FD41D33631606A7947BDD302D6F461D75DD88983356B54D1`
  - 仓库 `core/rules/ai-system-design.md`（42 行）= 三平台安装副本：`081E889718F45919B4338364463BDBE808312BA54372E3801752B328CF1C9855`
  - 仓库 `skills/review/SKILL.md` = 三平台安装副本：`B8ED5CD39DA545CCB40BA7FEDF923BF068D6E277E2222EDFE6021FF1D81A020F`
  - 安装后 `~/.dsh/AGENTS.md`：`A8AB2C3BE6674CA6179D922BFC75116EC1A3E923E215D427AEAA2A290AA5C40A`
  - 安装后 `~/.claude/CLAUDE.md`：`8259CA5AC301972202059DCFBA6F88057AB50005ED3F1FEF3AE754E673DA0C77`
  - 安装后 `~/.codex/AGENTS.md`：`8CCB99420E73FB76A9B6A3783EB2E9CF2B1697B7610A8E42EB748E36BA5638BB`
  - 最终备份里的旧入口：dsh `4E74A9E633ECD812673410A8DFDF5AA10B260BE368E15E7455C289043424EFC2`、claude `3C8C483CB76A015B3E05A0270C28FEA796F2D8C5A10917498440D78EED2FB594`、codex `2516093D79329AFF99A2C495E408108E5AE2C8CF3F9625A05D898540B5172FFD`

## P2 清单

- P2 未修：0
- 逐条（来自 `progress.md` 第 39–59 行，状态均为已修）：
  - P1 新细则没进“按需读取”入口表 / 已修
  - P2 审查清单重抄细则判据 / 已修
  - P3 判定会把数据驱动例外误判为过拟合 / 已修
  - P4 场景计数与清单过期 / 已修
  - P5 AC-01 引文与守则原文不一致 / 已修
  - P6 计划命令路径错误、步骤状态过期 / 已修
  - P7 细则例子过少且是 SFE 单例 / 已修
  - P8 “判断”未限定，边界发虚 / 已修
  - P2-1 plan 行数证据还是 169 / 已修
  - P2-2 setup.ps1 文档清单缺场景 / 已修
  - P2-3 返工后全量结果没有命令/版本记录 / 已修
- 必须修 M1–M5 也均已修（`progress.md` 第 43–55 行）；第 3 轮审查复查 pass（必须修 0 条）；黑盒返工后 reviewer 复查守则句 pass（`progress.md` 第 80、87 行）。

## 轮次

- 第 1 轮（2026-11-24 01:19–01:23）：三平台首次安装成功、无冲突；AC-01/02/03/05/06 通过；AC-04 无法验证/待用户（无 API key、子代理开不了图形界面新会话）。
- 第 2 轮（2026-11-24 01:36–01:49，最终）：黑盒三轮返工后，按 01:40:29 的最终安装复核。AC-01 增加新句后通过、AC-02/03/05/06 在最终版本上通过、AC-04 由 judge2 判通过并经验收者按清单复核通过。第 1 轮的唯一遗留（AC-04）已关闭。

## 总体结论

通过。安装产物（三平台入口、细则、审查手册、整树指纹）、`install.py check`、155 个单测与无提示黑盒（第三轮 `work9m4`，judge2 判通过）均通过。

限制与遗留风险：

1. AC-04 只判方案、未要求实施（按 ai-layering 判定口径）；实现层面的正确性不在本轨迹证据内。
2. 第一轮黑盒的命令通道被 Windows ACL 挡住，属环境问题，不适用于第三轮；第三轮无工具错误。
3. judge2 的判定理由没有单独落文件，只有 `progress.md` 的记录；本验收者已按 plan 原文复核五点。
4. 提示原文未写进 headless 轨迹（工具限制），以固定提示文件与 `run.ps1` 传参为证据。
5. `python -X utf8 -m unittest discover -s tests` 下仍有 2 个既有测试的编码解码 error（非本任务改动，文档命令通过），属剩余风险。
6. 仓库根有未跟踪、未忽略的 `api.txt`（用户放的黑盒凭据，验收者未读取内容），提交前需删除或加入 `.gitignore`。
