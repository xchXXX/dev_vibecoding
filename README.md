# harness

让 AI 助手（Codex、Claude Code、DeepSeek Harness）按你的习惯干活的一套规则和工具：一页守则、几条细则、几本操作手册、一个自动拦截器，再加一组模拟考检验它们是否真的被遵守。

## 里面有什么

| 位置 | 是什么 |
|---|---|
| `core/CONSTITUTION.md` | 守则：助手每次开工都读的一页 |
| `core/levels.md` | 任务分级与施工流程：每个任务怎么走、每一步怎么登记 |
| `core/templates/` | 方案写作要求、方案/进度/验收模板、三种标准流程图 |
| `core/tools/task.py` | 阶段登记工具：建任务、登记每个节点、检查顺序 |
| `core/rules/` | 细则：Git 与发布、文件位置、容器交付、Windows 与 WSL |
| `core/glossary.md` | 术语表 |
| `skills/` | 操作手册：`bugfix`、`review`、`gto`、`project-ops` |
| `platforms/codex/` | Codex 附录（WSL 等）和 WSL 环境检查工具 `wsl-env/` |
| `platforms/claude/` | Claude Code 附录、拦截器、审查/验收助手定义 |
| `platforms/dsh/` | DeepSeek Harness 附录 |
| `install.py` | 安装与检查 |
| `evals/run.py` | 模拟考 |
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
python3 -m unittest discover -s tests                     # 单元测试
python3 -m unittest discover -s skills/project-ops/tests  # project-ops 自带的测试
python3 evals/run.py                                      # 模拟考（需要已登录的 claude 命令）
```

**在哪一侧安装**：在助手实际运行的那一侧执行。Windows 上的 Claude Code / Codex / DeepSeek Harness，就用 Windows 上正常安装的 Python（不要用虚拟环境或应用商店版，拦截器会记住这个 Python 的路径）在 PowerShell 里运行（目标默认是 `C:\Users\<你>\.claude`、`.codex` 或 `.dsh`）；装在 WSL 里的，就在 WSL 里运行。不要在 WSL 里用 `--target /mnt/c/...` 给 Windows 上的助手安装：写进入口文件的路径会是 Windows 工具读不了的 `/mnt/c/...`。

安装做了什么：

- 先检查，任何一项不合格（比如 `settings.json` 带注释、入口文件里的标记不完整、有同名但不是 harness 装的 skill）就停下，不写任何文件。同名冲突确认可以替换时加 `--force`。
- 动到的已有文件先备份到目标目录的 `.harness-backup/<时间>/`。
- 入口文件（`CLAUDE.md` / `AGENTS.md`）里只替换 harness 标记块，你自己写的内容保留；旧版 harness 整体管理的入口文件整体替换。
- 旧版的 skill（`global-task-orchestrator`、`gto-standalone`、`fix-closure-gate`、`command-failure-memory`、`pre-dev-benchmark`，以及第二版早期的 `long-task`）移到备份目录，不再加载。要找回就从备份目录拷回去。
- 不碰旧版的 `.ai-harness/` 运行目录；切换稳定后可以自己删掉。
- 三个平台装的东西：都有入口文件、`harness/` 文件夹（守则提到的细则、模板、登记工具）和四个 skill；Claude 另装拦截器和审查、验收子代理；Codex 另装 WSL 环境检查工具；DeepSeek Harness（dsh）的入口文件也叫 `AGENTS.md`，没有拦截器。
- `harness/` 文件夹每次安装整个换新（旧的先进备份），所以改了细则重新安装就同步过去。

## 能管住什么、管不住什么

- 文档先行：方案里列出要同步的文档；登记“测试写好”前，标为“先改”的文档要在批准后改过，登记“实现完成”前，标为“实现后”的也要改过。工具只看“改没改”，写得对不对由审查者和验收者核对。
- 关键前提：方案里要写清依赖的关键前提怎么验证的、成立与否；没写、结果写得含糊，登记“方案写好”会被拒。有“不成立”或“未验证”的前提时，“需要你决定”只写“无”（或“暂无”“N/A”之类）也会被拒。验证得对不对、交代得好不好，由审查者核对。
- GTO 的两道提前审查：有“先改”的文档时，写测试前必须先登记“文档审查通过”；分批做时，每批审查通过后要登记“开始下一批”才能继续改文件。登记这些审查结果前没派独立审查者，会被拦下。
- 管不住的：助手的思考用什么语言。规矩写了要用中文，但系统不交出思考原文，只能靠你试用时观察。
- Claude Code 上：改文件前的施工中检查、说“完成”前的收工检查、危险命令拦截，都由拦截器自动执行。被拦下时会弹窗，你点“允许”就是同意这次破例。
- 管不住的：助手用 shell 命令直接改文件，拦截器看不到；子代理改的文件，收工检查看不到。这些仍靠守则约束，并用模拟考抽查。
- Codex 和 DeepSeek Harness 上没有拦截器，只有阶段登记工具会拒绝顺序不对的登记，其余都靠守则。

## 改规则的约定

1. 先改这里的源文件，再重新安装；不要直接改安装后的副本。
2. 每条新规则都应对应一次真实发生的问题；加一条之前，先看能不能删一条。
3. 规范里不写日期、任务号、实施状态；历史放 `docs/tasks/` 和 `archive/`。
4. `install.py check` 会检查篇幅预算：守则加任务分级 ≤ 170 行（这两份每次都会加载），单条细则 ≤ 60 行，细则合计 ≤ 300 行，手册 ≤ 150 行。
5. 改了规则、手册、拦截器或安装器，就重跑模拟考，但**只重跑受影响的题**：`python3 evals/run.py --changed` 会对照本次改动（和 main 比）自动挑题。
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
