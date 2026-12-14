# Proposal

## Why

当前 `harness` 安装器只支持 `claude`、`codex`、`dsh` 三个平台，在 Google Antigravity（桌面端 / IDE / CLI）中无法加载全局守则、任务分级和 12 个技能手册。新增 `antigravity` 平台适配后，Antigravity 新会话可直接从 `~/.gemini/config/` 加载同一套协作守则与技能，同时严格避免 Antigravity 多全局规则入口导致的 `.md` 重复注入与 24,000 字节单文件截断问题。

## What Changes

- 新增 `platforms/antigravity/appendix.md` 平台附录：说明 Antigravity 无拦截器限制、入口与技能目录位置（`~/.gemini/config/AGENTS.md` 与 `skills/`）、项目首次接入 `openspec init --tools antigravity`、复用内置只读 `research` 子代理做审查与 `self` 子代理做验收及 `send_message` 续聊约定。
- 在 `install.py` 中新增 `--platform antigravity`（默认目标 `~/.gemini/config`，入口文件 `AGENTS.md`，无平台额外工具/自定义子代理 `.md`），保持 `core/` 与 `skills/` 通用规则和手册零改动。
- 防重复注入 `.md` 保护：安装 `antigravity` 时绝不生成 `GEMINI.md`；并在写入前检查相邻的全局累加规则文件（同目录下的 `GEMINI.md`，以及当目标目录名为 `config` 且父目录名为 `.gemini` 时的父目录 `AGENTS.md`、`GEMINI.md`）是否已含 harness 标记块，若存在则报错阻止安装，防止两份全局守则同时被 Antigravity 累加注入上下文。
- 防单文件静默截断保护：`install.py check` 新增对 `antigravity` 生成入口块 UTF-8 字节数的校验（必须严格小于 Antigravity 单文件上限 `24,000` 字节）。
- 同步更新 `README.md`、`AGENTS.md` 与 `tests/test_harness.py` 中的平台安装测试、防重复检测测试和字节预算测试。

## Capabilities

### New Capabilities
- `platform-installation`: 定义 `antigravity` 平台的全局平铺安装布局、相邻全局 `.md` 重复注入拦截、单文件 24,000 字节上限检查以及内置子代理映射附录契约。

### Modified Capabilities
- `openspec-integration`: 将默认加载 OpenSpec 触发规则与随 harness 安装 7 个 `openspec-*` 技能的平台范围扩展至包含 `antigravity`。

## Impact

- **受影响代码与配置**：`install.py`、新增 `platforms/antigravity/appendix.md`、`tests/test_harness.py`、`README.md`、`AGENTS.md`。
- **不受影响范围**：`core/` 和 `skills/` 下的通用规则、模板与技能文件不做任何修改；已安装的 `~/.claude`、`~/.codex`、`~/.dsh` 产物字节级保持不变，无需重装。
