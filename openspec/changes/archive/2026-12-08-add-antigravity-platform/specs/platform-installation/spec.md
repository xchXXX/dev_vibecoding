# platform-installation Specification

## Purpose

统一定义多平台安装器对 Antigravity 全局配置目录的平铺安装行为、相邻全局规则文件的重复注入防护、单文件字节体积上限校验以及内置子代理映射规则，确保 Antigravity 会话加载唯一守则入口且不被截断。

## ADDED Requirements

### Requirement: Antigravity 全局配置平铺安装

安装器 SHALL 支持 `--platform antigravity`，默认目标目录为 `~/.gemini/config`（支持 `--target` 覆盖）。安装器 SHALL 在目标目录下写入唯一常驻规则入口 `AGENTS.md`（包含守则、任务分级与 Antigravity 平台附录）、`harness/` 按需细则与工具副本，以及 `skills/` 下的全部 harness 技能目录；安装器 SHALL NOT 生成 `plugin.json`、`GEMINI.md` 或自定义 `agents/*.md`。

#### Scenario: 安装到默认或指定目录

- **WHEN** 用户执行 `install.py install --platform antigravity --target <目录>`
- **THEN** `<目录>/AGENTS.md`、`<目录>/harness/tools/task.py` 与 `<目录>/skills/` 下的全部技能安装完成，入口中的 `<HARNESS_ROOT>` 替换为 `<目录>/harness` 的实际路径，且不生成 `GEMINI.md`、`plugin.json` 或 `agents/` 目录

#### Scenario: 保留入口文件中的用户既有内容

- **WHEN** 目标目录的 `AGENTS.md` 已包含用户在标记块之外编写的自定义说明，用户再次运行 `--platform antigravity` 安装
- **THEN** 安装器先将原 `AGENTS.md` 备份到 `.harness-backup/<时间戳>/`，仅更新 harness 标记块并保留用户的自定义说明

### Requirement: 拦截相邻全局规则文件的重复注入

为防止 Antigravity 将多个全局规则文件同时累加注入上下文，安装器在执行 `--platform antigravity` 写入任何文件前 SHALL 检查同目录下的 `GEMINI.md`，以及当目标目录位于 `.gemini/config` 时的上级 `.gemini/AGENTS.md` 与 `.gemini/GEMINI.md`。若上述任一相邻文件已包含 harness 标记（新版起止标记或旧版管理标记），安装器 SHALL 报错退出且不修改任何目标文件。

#### Scenario: 同目录存在含 harness 标记的 GEMINI.md

- **WHEN** 目标目录中已有包含 harness 标记块的 `GEMINI.md`，用户运行 `install.py install --platform antigravity --target <目录>`
- **THEN** 安装器以非 0 退出码终止并指明冲突的相邻规则文件路径，目标目录中的其他文件不被写入或覆盖

#### Scenario: 上级 .gemini 目录存在含 harness 标记的全局文件

- **WHEN** 目标路径为 `<家目录>/.gemini/config` 且 `<家目录>/.gemini/AGENTS.md` 或 `<家目录>/.gemini/GEMINI.md` 中包含 harness 标记块
- **THEN** 安装器以非 0 退出码终止并提示先清理上级重复入口，避免两份全局守则同时注入上下文

#### Scenario: 相邻文件不存在或不含 harness 标记

- **WHEN** 相邻路径下不存在 `GEMINI.md` 与上级全局文件，或相邻文件仅包含用户无关备注而不含 harness 标记
- **THEN** 安装器正常完成 `AGENTS.md` 的写入，不会误拦

### Requirement: Antigravity 单文件字节上限校验

`install.py check` SHALL 校验为 `antigravity` 生成的完整入口块 UTF-8 字节长度严格小于 `24000` 字节，防止 Antigravity 因单规则文件 24,000 字节上限而静默截断平台附录或结束标记。

#### Scenario: 入口块字节长度未超限

- **WHEN** 守则、任务分级与 Antigravity 平台附录拼装后的入口块小于 `24000` 字节，用户运行 `install.py check`
- **THEN** 检查通过且退出码为 0

#### Scenario: 入口块超出单文件字节上限

- **WHEN** 守则、任务分级或 Antigravity 平台附录膨胀使生成入口块达到或超过 `24000` 字节，用户运行 `install.py check`
- **THEN** 检查失败且退出码非 0，错误输出明确指出 Antigravity 入口字节数超出 24,000 字节上限

### Requirement: Antigravity 平台附录约定内置子代理与无拦截器行为

Antigravity 平台附录 SHALL 说明该平台无自动拦截器（改文件前主动查 `task.py status`），项目首次接入 OpenSpec 使用 `openspec init --tools antigravity`，在任意项目目录工作时不得新建与 `AGENTS.md` 内容重复或互相引用的 `GEMINI.md`，独立审查派发内置只读 `research` 子代理、独立验收派发内置 `self` 子代理，并通过 `send_message` 按返回会话编号续聊原代理以完成门禁内复查或复验。

#### Scenario: 平台附录写入入口块

- **WHEN** 安装器生成 `antigravity` 的 `AGENTS.md`
- **THEN** 入口文件包含 Antigravity 平台附录，明确写出 `openspec init --tools antigravity`、禁止新建项目级重复 `GEMINI.md`、`research` 与 `self` 子代理分工以及 `send_message` 续聊约定
