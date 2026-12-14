# Tasks

## 1. 先改定义行为的规则文档

- [x] 1.1 `core/levels.md`：用尽量少的行定义 AI 行为任务、黑盒=无提示 AI 轨迹测试、验收必须有轨迹证据、环境不可用不能 done；写明“安装产物验收”和“AI 轨迹黑盒”分开；补 P2 全修口径。先做 P2-5 去重，给这节腾行数（上限 170，当前 157）。
- [x] 1.2 `core/templates/plan.md`：加“AI 行为与黑盒测试”一节（测试场景/无提示方式/看哪些轨迹和产物/判定人；不涉及写“不涉及：原因”）；验收点写法补轨迹证据要求。
- [x] 1.3 `core/templates/plan-writing.md`：写明 AI 行为判定、无提示测试怎么写、什么算轨迹证据、判定人独立；补 P2 全修和“P2 过大由用户决定新任务”。
- [x] 1.4 `core/templates/acceptance.md`：加“安装产物验收”和“AI 轨迹黑盒测试”两栏/两节；P2 未修条数；轨迹证据（任务提示、轨迹/产物位置、逐条判定、限制）。
- [x] 1.5 `core/templates/progress.md`：加 P2 清单（每条已修/新任务/待用户）和 AI 轨迹测试记录位。
- [x] 1.6 `skills/review/SKILL.md`：P2 不再冻结，必须修复或用户决定新任务；done 前 P2 清零；审查清单加 AI 行为/轨迹证据核对。
- [x] 1.7 `skills/gto/SKILL.md`：同步 P2 全修和 AI 轨迹黑盒；GTO 的测试/角色表与轨迹测试衔接。
- [x] 1.8 `platforms/{dsh,claude,codex}/appendix.md`：写明无提示轨迹测试在各平台怎么做、能提供什么证据、环境不可用怎么记；Claude 登录不可用时不能冒充。
- [x] 1.9 `README.md`（实现后）：补“黑盒=AI 轨迹”“P2 全修”“AI 行为任务必须轨迹测试”。

## 2. 修复上一任务的全部 P2

- [x] 2.1 R-1 `core/templates/flows/gto.md`：补“审查通过且有下一批 → 登记 batch → 下一批”节点。
- [x] 2.2 R-2 全量执行人措辞统一：主协调者负责并执行一次，可委托一人代跑；`levels`/`gto`/`review`/`plan-writing`/`test-gates` spec 一致。
- [x] 2.3 R-3 红测试执行人统一：Claude 由 acceptor 执行并回报；实现者可以运行红测试但不得修改；review 手册与 review-loop spec/design 一致。
- [x] 2.4 R-4 regular 无角色表：明确“不填角色表时不核对，建议填；填了只写编号”，与 `task.py` 行为一致。
- [x] 2.5 R-5 只读审查者测试全文落盘路径写死（如 `tests/review/` 或 Lead 指定路径），归属记录；旧任务 AC-09 口径记录。
- [x] 2.6 P2-5 去重：`levels.md` 作为门禁单一真源，`gto`/`review`/`plan-writing`/模板引用，不重复定义；同时给 1.1 腾篇幅。

## 3. `dsh headless` 盲测与最小场景库

- [x] 3.1 验证 `dsh headless` 能启动新会话并加载新安装的全局规则（简单任务跑通；安装新规则后再确认读到新守则；不能就记录并暂停问用户，不用 Claude）。
- [x] 3.2 建最小场景库 `evals/dsh-blackbox/`：`README.md`（怎么跑、判定清单、token 控制、最新 harness 校验）、`run.ps1`（包装 `dsh headless`，从环境读 `DEEPSEEK_API_KEY`）、`verify-harness.ps1`（对比安装后的 AGENTS.md/harness/skills 与仓库源文件，输出指纹）、`prompts/`（两个普通任务提示，不含规则）、`fixtures/`（多批 regular 和 GTO 的小项目）；每个场景只测要点。
- [x] 3.3 备份真实 `~/.dsh`（记录备份路径），安装新规则；安装前后核对 `AGENTS.md`、skills；用 `verify-harness.ps1` 确认安装与仓库一致，记录 harness 指纹；不一致不得开测。
- [x] 3.4 用 `dsh headless` 依次执行两个场景：多批 regular 和 GTO；提示只写业务，不写规则/角色/batch/失败测试/门禁；保存轨迹/事件和产物。
- [x] 3.5 独立判定者按清单判定：是否自己建角色表/命名、每批登记 batch、让审查者写失败测试、按门禁跑全量、done 后新建任务；只保留判定要点的产物，记录证据和限制。
- [x] 3.6 若不通过，修规则/模板后重新安装、重测；记录每轮轨迹和结论。环境不可用则 paused，不用 Claude 代替。

## 4. 整体验证

- [x] 4.1 `python install.py check` 通过（篇幅、日期、引用、预算）；`CONSTITUTION`+`levels` ≤170、`review`/`gto` ≤150。
- [x] 4.2 `python -m unittest discover -s tests` 全过（本次主要是文本，不应改代码；如改 `task.py` 另计）。
- [x] 4.3 不跑 Claude 模拟考（用户明确不用 Claude）；如未来需要模拟考，另立任务。
- [x] 4.4 旧任务记录补“P2 移交本任务、AI 轨迹测试待补”说明；本任务 `progress.md`/`acceptance.md` 记录轨迹证据和 P2 清零。
- [x] 4.5 独立审查、独立验收通过后 `openspec archive blackbox-ai-trajectory`；归档后 `openspec validate --all` 通过。

## Workflow follow-up

- [x] 与 `20261117-harden-long-task-workflow` 的 P2 移交记录写入两边 progress。
- [x] 如果轨迹测试暴露出 AI 不遵守规则，按新任务/返工流程修，不在验收里放行。
