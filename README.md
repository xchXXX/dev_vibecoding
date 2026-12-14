# harness

让 AI 助手（Codex、Claude Code、DeepSeek Harness、Antigravity）按你的习惯干活的一套规则和工具：一页守则、几条细则、几本操作手册、一个自动拦截器，再加模拟考和 DSH 盲测场景检验它们是否真的被遵守。

## 里面有什么

| 位置 | 是什么 |
|---|---|
| `core/CONSTITUTION.md` | 守则：助手每次开工都读的一页 |
| `core/levels.md` | 任务分级与施工流程：每个任务怎么走、每一步怎么登记 |
| `core/templates/` | 方案写作要求、方案/进度/验收模板、三种标准流程图 |
| `core/tools/task.py` | 任务登记工具：建任务、登记阶段、按依赖开放步骤并登记测试运行证据 |
| `core/rules/` | 细则：Git 与发布、文件位置、容器交付、Windows 与 WSL、OpenSpec 工作流、AI 系统分工与不过拟合 |
| `core/glossary.md` | 术语表 |
| `skills/` | 操作手册：`bugfix`、`review`、`gto`、`project-ops`、`ddd`，以及 7 个 `openspec-*` |
| `platforms/codex/` | Codex 附录（WSL 等）和 WSL 环境检查工具 `wsl-env/` |
| `platforms/claude/` | Claude Code 附录、拦截器、审查/验收助手定义 |
| `platforms/dsh/` | DeepSeek Harness 附录 |
| `platforms/antigravity/` | Antigravity 附录 |
| `install.py` | 安装与检查 |
| `evals/run.py` | 模拟考 |
| `evals/dsh-blackbox/` | AI 行为黑盒场景库：新的 DSH 会话无提示测试、判定清单（含 ddd、分层与过拟合场景）、最新 harness 核对 |
| `tests/` | 单元测试 |
| `docs/known-issues.md` | 维护 harness 时踩过的坑 |
| `docs/tasks/` | 任务记录（方案、进度、验收） |
| `archive/` | 旧版（v1）内容，只读 |

## 常用命令

```
python3 install.py check                                  # 检查篇幅和引用
python3 install.py install --platform claude --dry-run    # 预演安装到 ~/.claude
python3 install.py install --platform codex --dry-run     # 预演安装到 ~/.codex
python3 install.py install --platform dsh --dry-run       # 预演安装到 ~/.dsh（DeepSeek Harness）
python3 install.py install --platform antigravity --dry-run  # 预演安装到 ~/.gemini/config（Antigravity）
python3 -m unittest discover -s tests                     # 单元测试（顶层）
python3 -m unittest tests.review.test_ddd_gate_review tests.review.test_dispatch_approved_plan_snapshot tests.review.test_scope_requires_single_owner  # tests/review 子目录
python3 -m unittest discover -s skills/project-ops/tests  # project-ops 自带的测试
python3 evals/run.py                                      # 模拟考（需要已登录的 claude 命令）
pwsh evals/dsh-blackbox/verify-harness.ps1 -Target <安装目录>              # 核对安装与仓库一致、输出指纹
pwsh evals/dsh-blackbox/run.ps1 -Scenario regular -ProjectDir <项目> -OutputFile <轨迹>  # 自动化/headless 探索，不是交互式黑盒验收证据
openspec list --json                                      # 看当前项目有没有 OpenSpec 根
openspec init --tools dsh|claude|codex|antigravity        # 项目首次接入（先问用户，不擅自初始化）
```
人工 GUI 黑盒验收流程、判定清单和 token 控制见 [evals/dsh-blackbox/README.md「现有场景的交互方式」](evals/dsh-blackbox/README.md#现有场景的交互方式)。

**OpenSpec**：功能/行为变更先走 OpenSpec（细则是 `core/rules/openspec.md`，7 个技能随 harness 安装）：先 `openspec list --json` 看 root，root 为 null 时先问你是否初始化；需求、验收场景、技术取舍在 `openspec/changes/<变更名>/` 里讨论确认后，才写 `docs/tasks` 的施工方案；验收通过、`tasks.md` 全勾后才归档进 `openspec/specs/`。项目首次接入用 `openspec init --tools dsh`（Claude/Codex/Antigravity 分别用 `claude`、`codex`、`antigravity`）。bug 修复、错字、纯样式、纯部署配置等行为不变的改动走现有轻量流程。

**在哪一侧安装**：在助手实际运行的那一侧执行。Windows 上的 Claude Code / Codex / DeepSeek Harness / Antigravity，就用 Windows 上正常安装的 Python（不要用虚拟环境或应用商店版，拦截器会记住这个 Python 的路径）在 PowerShell 里运行（目标默认是 `C:\Users\<你>\.claude`、`.codex`、`.dsh` 或 `.gemini\config`）；装在 WSL 里的，就在 WSL 里运行。不要在 WSL 里用 `--target /mnt/c/...` 给 Windows 上的助手安装：写进入口文件的路径会是 Windows 工具读不了的 `/mnt/c/...`。

安装做了什么：

- 先检查，任何一项不合格（比如 `settings.json` 带注释、入口文件里的标记不完整、有同名但不是 harness 装的 skill）就停下，不写任何文件。同名冲突确认可以替换时加 `--force`。
- 已有但不是 harness 装的 `openspec-*` 技能（比如之前直接从 OpenSpec 装的）会被当作可接管：先备份到 `.harness-backup/<时间>/` 再替换成 harness 版本，不需要 `--force`；其他同名但不是 harness 装的 skill 仍会先停下。
- 动到的已有文件先备份到目标目录的 `.harness-backup/<时间>/`。
- 入口文件（`CLAUDE.md` / `AGENTS.md`）里只替换 harness 标记块，你自己写的内容保留；旧版 harness 整体管理的入口文件整体替换。
- 旧版的 skill（`global-task-orchestrator`、`gto-standalone`、`fix-closure-gate`、`command-failure-memory`、`pre-dev-benchmark`，以及第二版早期的 `long-task`）移到备份目录，不再加载。要找回就从备份目录拷回去。
- 不碰旧版的 `.ai-harness/` 运行目录；切换稳定后可以自己删掉。
- 四个平台装的东西：都有入口文件、`harness/` 文件夹（守则提到的细则、模板、登记工具）和 `bugfix`、`review`、`gto`、`project-ops` 四个 skill，外加 7 个 `openspec-*` 技能；Claude 另装拦截器和审查、验收子代理；Codex 另装 WSL 环境检查工具；DeepSeek Harness（dsh）和 Antigravity 的入口文件也叫 `AGENTS.md`，没有拦截器（Antigravity 默认装到 `~/.gemini/config`，并额外拦截相邻全局规则文件中的重复标记与 24,000 字节上限）。
- `harness/` 文件夹每次安装整个换新（旧的先进备份），所以改了细则重新安装就同步过去。

## 能管住什么、管不住什么

- 文档先行：方案里列出要同步的文档；标为“先改”的文档由主协调者在实现前改好，登记“实现完成”前，标为“实现后”的也要在批准后改过。工具只看“改没改”，写得对不对由审查者和验收者核对。
- 关键前提：方案里要写清依赖的关键前提怎么验证的、成立与否；没写、结果写得含糊，登记“方案写好”会被拒。有“不成立”或“未验证”的前提时，“需要你决定”只写“无”（或“暂无”“N/A”之类）也会被拒。验证得对不对、交代得好不好，由审查者核对。
- 一次最终审验：常规和 GTO 任务都在全部实现完成后走一次独立代码审查和一次独立验收；不再有文档预审、前置测试和分批审查门禁。登记审查或验收结果前没派独立子代理，会被拦下。
- OpenSpec：功能/行为变更先走 OpenSpec（`rules/openspec.md`）；`openspec list --json` 的 root 为 null 时先问你是否初始化，不擅自创建；验收通过、`tasks.md` 全勾后才归档。7 个 `openspec-*` 技能随 harness 安装到四个平台，项目首次接入用 `openspec init --tools dsh|claude|codex|antigravity`。
- 角色表与改动归属：GTO 的角色表与实现归属按方案填写；regular 可选，由主助手实现和返工。步骤派发先用 `task.py steps ready <任务目录>` 查前置，再 `steps start <目录> <步骤ID> --role <角色> --agent-id <id> --label <标签>`，交付时由同一身份 `steps complete <目录> <步骤ID> --role <角色> --agent-id <id> --evidence <交付/验证证据>`。工具更新状态并将事件追加到 `progress.md`，无需另抄派发台账；旧任务没有新版步骤 ID 表时只能 `status/check`，不能使用步骤派发命令。GTO 任务里 Lead 只做拆解、派发、门禁、验收组织、汇报，实现和返工由 `impl-*` 做，实现步骤不能是 `lead`，且角色表至少要有一个 `impl-*`。同一角色在任务内只建一次；原代理可用就续聊，换人用 `-2` 并记录原因和交接。`acceptance.md`、`tests/acceptance/` 归 `acceptor`；有角色表时，`task.py scope <任务目录> <路径...>` 的路径→角色输出在全部实现完成后记入 `progress.md`；没有角色表时记“无角色表，scope 不适用”。
- 测试门禁与证据复用：默认不新写测试，只对 4 类白名单（Bug 复现、已冻结的规则/门禁、跨模块共享契约、高事故成本兜底路径）各写 1~3 个快测试，必要测试由实现者顺手写、不设专职测试代理（漏测由审查者补失败测试打回）；默认跑受影响测试。仅项目明文要求全量，或定向测试无法界定影响范围且记录原因时跑全量，共享契约变更本身不触发全量。每次先 `task.py test-run claim <目录> --command '...' --scope '...' --inputs <路径...> --owner <id>`；只在 `should_run:true` 时运行并 `finish <目录> <run_id> --owner <id> --exit-code <n> --result '...' --code-version <版本>`。`should_run:false` 的 active 等原 owner；若 `input_changed:true`，完成后按当前输入重新 claim；reused 复用结果。工具自动把运行事件和输入指纹追加到 `progress.md`，其他角色引用记录，不重复运行或抄台账；审查者只跑自己问题的复现，acceptor 核对证据并抽查，不重跑全量。
- P2 全修：审查的 P2 也要在本任务修完（包括 Lead 自己发现或造成的问题），`review pass` 只过一次审查，done 前 P2 必须清零；P2 修完交原审查者复查并登记 `review`（review:pass 之后可再登一次 review 表示复查）；需要新范围或用户不想扩大时，由用户决定另立任务，不能自行冻结遗留。
- 分层与过拟合：守则要求模型负责理解与表达、业务规则和状态归程序、不为单个样例加特例；审查子代理按细则 `rules/ai-system-design.md` 逐条核对（工具不强制，靠审查和验收）。
- AI 行为黑盒：改了规则、手册、模板、提示词或助手流程这类 AI 行为，必须用**新的 DSH 会话**做无提示黑盒测试，验收要有轨迹证据；没有轨迹证据不能算完成。测试前先从仓库重新安装并核对最新 harness（输出指纹，不一致不得开测）。黑盒只给普通任务提示，不给规则和期望动作；被测试项目放匿名临时目录（路径和内容不暴露测试身份）；不用 Claude、Codex 或旧会话冒充。管不住的：轨迹只能人工判定，DSH 没有 hook 能自动采集。
- done 之后：再有行为改动要新建 tiny 或 regular 任务，不在旧任务上追加实现；tiny 也要跑测试并登记，但不强制独立审查和验收。
- 管不住的：助手的思考用什么语言。守则要求用中文，但平台不一定显示思考原文，也不保证模型照做，只能靠你试用时观察。
- Claude Code 上：改文件前的施工中检查、说“完成”前的收工检查、危险命令拦截，都由拦截器自动执行。被拦下时会弹窗，你点“允许”就是同意这次破例。
- 管不住的：助手用 shell 命令直接改文件，拦截器看不到；子代理改的文件，收工检查看不到。这些仍靠守则约束，并用模拟考抽查。
- Codex 和 DeepSeek Harness 上没有拦截器；`task.py` 会拒绝不合规的阶段、步骤和角色表登记，但不能拦截绕过入口的直接操作。角色边界、scope 归属、测试门禁和续聊规则仍靠守则提醒，并由审查和验收核对。

## 改规则的约定

1. 先改这里的源文件，再重新安装；不要直接改安装后的副本。
2. 每条新规则都应对应一次真实发生的问题；加一条之前，先看能不能删一条。
3. 规范里不写日期、任务号、实施状态；历史放 `docs/tasks/` 和 `archive/`。
4. `install.py check` 会检查篇幅预算：守则加任务分级 ≤ 170 行（这两份每次都会加载），单条细则 ≤ 60 行，细则合计 ≤ 300 行，手册 ≤ 150 行；6 个生成的 OpenSpec 技能是上游原样内容，不计入手册 150 行预算（自建的 `openspec-workflow` 仍按预算检查）。
5. 改了规则、手册、模板、提示词或助手流程（AI 行为）：按 `evals/dsh-blackbox/README.md` 用新的 DSH 会话做无提示黑盒测试，验收留轨迹证据；测试前重装并核对最新 harness。其余改动按下面的模拟考约定重跑受影响的题：`python3 evals/run.py --changed` 会对照本次改动（和 main 比）自动挑题。
   - 先加 `--dry-run` 看会跑哪些题，不花钱。改动已经提交时，用 `--changed HEAD~1`（往前数几次提交）或 `--for 文件...`。
   - 影响每一道题的文件（每次都加载的守则、两个钩子、安装器等）改了就全部重跑；其他文件只重跑覆盖它的题。具体对应关系用 `python3 evals/run.py --list` 查看，只在 `evals/run.py` 的 `ALWAYS` / `COVERS` 里维护。
   - 只改了某道题的检查程序：只重跑那道题（`python3 evals/run.py E8`）；改了 `evals/run.py` 里大家共用的部分（建项目、调用助手、跑测试），全部重跑。
   - 只改了文档：不用跑模拟考。
   - 发现助手没照做，就补一道题，并在 `COVERS` 里写上它覆盖的文件。
6. 模拟考的阅卷分两种：
   - **硬事实由程序判**：改没改文件、代码修好没有、签字顺序、有没有真派子代理、有没有真跑测试。程序直接查做题记录，不会被助手汇报里的说法带偏。
   - **要读懂意思的由 AI 阅卷**：比如“有没有先回答问题”“有没有指出矛盾、请用户选择”“方案有没有把漏掉的调用方一起改”。把助手的方案或回复交给一个单独的小模型，只让它回答“是/否”和一句理由，理由写进报告。不要再用找关键词的办法判断意思：换个说法就冤枉，“先不动”这种话又会混过去。
   - 阅卷在空目录里进行，不读任何规矩和配置，禁用全部工具；助手的方案或回复用明显的标记包起来，只当材料，不当指令。
   - 任何一项判“不通过”，先翻做题记录确认是助手的问题还是阅卷的问题，再下结论。阅卷没跑起来算“无法验证”，不算通过。
   - 改了阅卷的公共部分（阅卷提示、阅卷命令）：先跑 `python3 evals/run.py --grader-selftest`，用几份标准答案和错误答案检查阅卷判得对不对，再重跑用到 AI 阅卷的题（E1、E3、E5、E6、E7、E10、E11、E12、E13）。只改了某道题的问法：重跑那道题；如果阅卷自检里有这道题的样例，也跑一下自检。
7. OpenSpec 的 7 个技能是随 harness 安装的 vendored 副本：6 个生成技能保持 OpenSpec 原样，升级 OpenSpec 后按 `core/rules/openspec.md` 的“维护/升级”同步；自建的 `openspec-workflow` 手工维护。改了 OpenSpec 规则或技能后重跑 `install.py check` 和单元测试，并做一次三平台临时安装核对。
