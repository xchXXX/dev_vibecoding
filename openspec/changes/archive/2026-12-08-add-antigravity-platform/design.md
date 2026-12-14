# Design

## Context

`install.py` 目前维护三个平台的平铺安装定义（`claude`、`codex`、`dsh`），见 `proposal.md` 的背景动机。Antigravity 的全局自定义根目录为 `~/.gemini/config`，具备两项区别于前三个平台的运行约束：

1. **多全局入口累加加载**：Antigravity 会同时发现并累加注入 `~/.gemini/AGENTS.md`、`~/.gemini/GEMINI.md`、`~/.gemini/config/AGENTS.md`、`~/.gemini/config/GEMINI.md` 及 `~/.gemini/config/rules/*.md`，去重仅按单个解析路径生效。若两个不同文件各含一份守则，会造成双倍上下文重复注入。
2. **单规则文件 24,000 字节截断上限**：Antigravity 对每个规则文件（展开引用后）施加强制 24,000 字节上限，超出部分按行静默截断。当前 `CONSTITUTION.md` + `levels.md` + 平台附录拼装后已达约 22.8~23.7 KB，距离上限余量不足 1.2 KB。

## Goals / Non-Goals

**Goals:**
- 以零特殊目录层级的平铺结构复用 `install.py` 现有安装管线，把 `antigravity` 安装到 `~/.gemini/config/`。
- 从机制上防止相邻全局 `.md` 重复注入与 24,000 字节超长静默截断。
- 保持 `core/` 与 `skills/` 通用文件字节级不变，不影响已安装的 `claude`、`codex`、`dsh` 环境。

**Non-Goals:**
- 不为 Antigravity 移植 Claude Code 的 `PreToolUse` / `Stop` 会话 JSONL 拦截器（两者的工具名与轨迹结构完全不同）。
- 不生成 `plugin.json` 插件包装层或自定义 `agents/*.md` 文件（直接复用 Antigravity 内置 `research` 与 `self` 子代理）。
- 不修改 `core/rules/openspec.md` 或 `skills/openspec-workflow/SKILL.md` 中的通用文本。

## Decisions

### 1. 直接平铺安装到 `~/.gemini/config` 而非打包为 `plugins/harness/`

- **决定**：`PLATFORM["antigravity"] = {"entry": "AGENTS.md", "default": Path.home() / ".gemini" / "config", "extra": None}`。
- **理由**：实测 Antigravity 语言服务在自定义根目录下直接将顶层 `AGENTS.md` 识别为 `ALWAYS_ON` 规则、扫描 `skills/<name>/SKILL.md` 为按需技能，且**不会**将 `harness/` 子目录内的按需 `.md`（细则、模板、术语表）自动注入规则集。该结构与 `codex`、`dsh` 完全同构，无需额外维护 `plugin.json` 或多套一层目录。
- **备选方案（已放弃）**：打包为 `~/.gemini/config/plugins/harness/`。虽然在 UI 中多一个插件卡片开关，但引入了多余目录层级与 `plugin.json` 特例分支，违背守则“有更短、更直接的就用更短的”。

### 2. 安装前扫描相邻全局规则文件拦截重复 harness 标记

- **决定**：在 `plan_conflicts`（写入前预检阶段）中，当 `platform == "antigravity"` 时检查候选相邻全局规则文件：
  1. `target / "GEMINI.md"`
  2. `target / "rules" / "AGENTS.md"` 与 `target / "rules" / "GEMINI.md"`
  3. 若 `target.name == "config"` 且 `target.parent.name == ".gemini"`，额外检查 `target.parent / "AGENTS.md"` 与 `target.parent / "GEMINI.md"`
  只要上述任一已存在文件中含有 `BEGIN`（`<!-- harness-v2:begin -->`）、`END` 或 `LEGACY_MARK`（`ai-harness:managed-global-agents`），直接抛 `InstallError` 终止安装并列出冲突路径（即使传 `--force` 也不自动跨文件静默保留两份，要求用户先清理重复入口）。
- **理由**：只拦含 harness 标记的相邻文件，既不会误伤用户在其他文件里写的无关个人笔记，又能 100% 杜绝多份 harness 守则被 Antigravity 累加注入。

### 3. 在 `install.py check` 中强制校验 `antigravity` 入口字节上限

- **决定**：在 `BUDGET` 中新增 `"antigravity_entry_bytes": 24000`（校验条件 `len(entry_block( representative_hdir ).encode("utf-8")) < 24000`，代表路径取典型的 `~/.gemini/config/harness` 展开路径与通用占位长度中较长者，确保在常见 Windows/Linux 用户路径下均留有余量，例如预算定为 `23500` 字节以内或对真实 `Path.home() / ".gemini" / "config" / "harness"` 校验 `< 24000`）。具体采用：以 `max(len(Path.home() / ".gemini/config/harness"), 64)` 长度的代表路径生成 `entry_block("antigravity", ...)`，要求 UTF-8 字节数 `< 23600`（为入口文件中用户可能手写的少量自定义头部留出至少 400 字节余量，同时在 `install()` 合并完用户既有文本后对最终 `new_entry.encode("utf-8")` 再校验 `< 24000`！）。
- **理由**：同时在静态 `check()`（守住仓库源文件膨胀）和动态 `install()`（守住合并用户笔记后的实际落盘文件 `< 24000` 字节）两处把关，彻底消除尾部被静默截断的隐患。

### 4. 子代理映射写入 `platforms/antigravity/appendix.md`

- **决定**：在 `platforms/antigravity/appendix.md` 中精炼说明（控制在 ~35 行以内，节省字节预算）：
  - 无自动拦截器，改文件前跑 `task.py status`；
  - OpenSpec 初始化命令为 `openspec init --tools antigravity`（已核实 `openspec 2.0.0` 原生支持，生成项目 `.agents/skills/openspec-*`）；
  - 独立审查用 `invoke_subagent(TypeName="research", Role="reviewer", ...)`（宿主强制只读沙箱），独立验收用 `invoke_subagent(TypeName="self", Role="acceptor", ...)`（可跑命令，提示词约定不改项目文件），GTO 实现角色 `impl-*` 用 `TypeName="self"`；返工与复查用 `send_message(Recipient=<conversationId>, ...)` 续聊同一个子代理会话。

## Risks / Trade-offs

- **[Risk] 用户在 `~/.gemini/config/AGENTS.md` 中写了过长的自定义笔记导致合并后超过 24,000 字节** → Mitigation：`install()` 在写入前校验合并后的 `new_entry` UTF-8 字节长度，一旦 `>= 24000` 字节直接报 `InstallError` 拒绝写入并提示当前字节数与上限。
- **[Risk] 项目已执行 `openspec init --tools antigravity` 生成 `.agents/skills/openspec-*`，与全局 `~/.gemini/config/skills/openspec-*` 同名** → Mitigation：已实测核实 Antigravity 按优先级对同名技能去重（工作区覆盖全局），不会在提示词中注入两份同名技能，且技能正文采取按需渐进加载。
