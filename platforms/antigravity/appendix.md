# Antigravity 平台附录

只在 Google Antigravity 上加载。harness 所在位置：`<HARNESS_ROOT>`（安装时写入实际路径）。

## 已知限制

Antigravity 没有安装 harness 自动拦截器（hook），守则里的“方案批准前不改文件”“只改范围内文件”“强推前必须确认”在这里靠主动自查保证。改文件前先运行 `task.py status <任务目录>` 确认处于可改阶段；做强推、删分支等不可逆操作前先向用户说明影响并等明确同意。

## 入口、技能与防重复规则

- 全局守则入口是 `~/.gemini/config/AGENTS.md`，技能在 `~/.gemini/config/skills/`，细则与工具在 `<HARNESS_ROOT>`，由安装器统一生成；要改规则请改 harness 仓库后重装，不要手改安装副本。
- Antigravity 会同时累加读取目录中的 `AGENTS.md` 与 `GEMINI.md`（仅按文件路径去重，不按内容去重）。在任意项目目录工作时，只维护该项目特有的差异化规则，**严禁新建与 `AGENTS.md` 内容相同或互相引用的 `GEMINI.md`**；若发现项目同目录同时存在内容重复的 `AGENTS.md` 与 `GEMINI.md`，主动提醒用户清理重复文件。

## OpenSpec

- 项目首次接入：先在项目根跑 `openspec list --json` 看 `root`；`root` 为 null 时先问用户是否执行 `openspec init --tools antigravity`，不要擅自创建。
- 7 个 `openspec-*` 技能已随 harness 安装到 `~/.gemini/config/skills/`；完整工作流见 `<HARNESS_ROOT>/rules/openspec.md`。

## 运行命令

- Windows 与 WSL 的分工和路径规则见 `<HARNESS_ROOT>/rules/windows-wsl.md`。
- 运行阶段登记工具写成 `<python> "<HARNESS_ROOT>/tools/task.py" ...`（Windows 上优先用 `python`，找不到时试 `python3`、`py -3`）。
- 终端沙箱或目录权限拦截命令时，如实向用户说明原因或按宿主权限提示请求授权，不要绕过边界，也不要把未执行的命令说成已验证。

## 子代理与持久角色

- **独立审查（`reviewer`）**：用 `invoke_subagent` 派发内置只读 `research` 子代理（`TypeName="research"`，`Role="reviewer"`）。`research` 运行在只读无网沙箱中、不能执行命令：由主协调者把 `git status`、`git diff` 原文及改动文件清单转交给它；审查提出的失败测试由主协调者原样落盘到 `tests/review/`，实现者不得修改。
- **独立验收（`acceptor`）与 GTO 实现（`impl-*`）**：用 `invoke_subagent` 派发内置 `self` 子代理（`TypeName="self"`，`Role` 填方案角色表编号如 `acceptor`、`impl-backend`）。`acceptor` 可运行命令和测试，约定只写任务目录下的 `acceptance.md` 与 `tests/acceptance/`，不修改产品代码。
- **同角色续聊与步骤登记**：同一角色在任务内只建一次，记下 `invoke_subagent` 返回的 `conversationId`；返工、门禁内复查和复验都用 `send_message(Recipient=<conversationId>, ...)` 发回原代理续聊，不重建。只有原代理不可用时才用 `-2` 后缀换人，并在 `steps start` 同时记录换人原因和交接包。
- 派发前运行 `task.py steps ready <任务目录>`，开始和交付分别登记 `steps start` / `steps complete`；多代理共享正式回归前先 `test-run claim` 并复用有效结果。有角色表时，全部实现完成后必须运行 `task.py scope <任务目录> <改动路径...>` 并把输出记入 `progress.md`；无角色表时记“无角色表，scope 不适用”。

## AI 行为黑盒

- 验收由独立 `acceptor` 通过目标 Agent 的正常产品入口在全新独立会话中逐轮发送普通业务提示互动，不展示规则、角色或期望动作；记录提示原文、可观察的工具调用、上下文来源、状态变化与产物，不要求私有思维链。测试 harness 通用守则时用新 DSH 会话；测试 Antigravity 平台自身或其他业务项目时用各自正常入口。
