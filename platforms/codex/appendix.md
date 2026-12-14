# Codex 平台附录

只在 Codex 上加载。harness 所在位置：`<HARNESS_ROOT>`（安装时写入实际路径）。

## 已知限制

Codex 没有拦截器（hook），守则里的“强推前必须确认”“只改范围内文件”“方案批准前不改文件”等在这里只是提醒，不是强制。改文件前先运行 `task.py status <任务目录>` 确认已经登记到可以改动的阶段；做强推这类操作前自己对照守则检查一遍。

有新版步骤 ID 表时，派发前运行 `task.py steps ready <任务目录>`，开始/交付分别登记 `steps start` / `steps complete`；工具更新步骤状态并追加事件。旧任务无步骤 ID 表时仍可 `status/check`，不能调用步骤派发命令。测试先 `task.py test-run claim`，只有 `should_run:true` 才执行并 `finish`；active 等原 owner，若 `input_changed:true` 则完成后重新 claim，reused 引用已有记录，工具自动保存输入指纹，不抄重复台账。命令格式见《任务分级与施工流程》“每个任务都这样走”和“测试与门禁”。

## 写命令

Windows 与 WSL 的分工和路径规则见 `rules/windows-wsl.md`。此外：

- 带空格或中文的路径作为单独参数并正确加引号；如实判断目标命令的退出码，不让后面的成功命令把它盖掉。
- 正则、JSON、长文本不要塞进多层引号的一行命令里，改用 Python 参数、JSON 文件或 heredoc。
- 把多个候选目录交给 `rg`、测试或构建前，先去掉不存在的可选目录；必需目录缺失就报告。允许“没搜到”的探索性搜索写成 `rg ... || test $? -eq 1`。
- 一次性排障脚本放 `.tmp/` 并在完成后清理。
- 路径转换也可以用 `<HARNESS_ROOT>/wsl-env/bin/resolve-wsl-path.py --path <路径> --json`。

## 工具与依赖分层

- 机器公共工具（`git`、`jq`、`rg`、Linux 版 `node`/`npm` 等）装在当前 WSL 发行版，清单在 `<HARNESS_ROOT>/wsl-env/config/wsl-tool-baseline.json`。`provision-wsl.py` 默认只出计划，明确同意后才安装缺的包；`sudo` 不自动执行。
- 项目依赖留在项目自己的 `requirements*.txt`、`pyproject.toml`、`package.json` 和锁文件里，装进项目的 Linux venv / node_modules；不提升为系统包，不跨项目共用。
- 缺工具时不要用 Python 临时代替 `jq`、`rg` 这类系统工具，也不要换平台绕过。广泛升级、卸载、新增第三方源、来源不明的包，先说明原因并取得同意。

## 项目环境检查

项目第一次运行、测试或构建前，在 WSL 中运行一次（需要 Python 3.11 及以上）：

```
python3 <HARNESS_ROOT 的 WSL 路径>/wsl-env/bin/project-env-doctor.py \
  --project-root <Linux项目路径> --environment <项目路径>/config/ai/environment.json --json
```

入口缺失就报告，不在其他目录里搜索替代品。

## 浏览器与电脑操作

用当前宿主实际提供的官方能力。工具没加载就报告，不靠强行开启、临时桥接或换平台掩盖。

## OpenSpec

- 项目首次接入：在项目根跑 `openspec init --tools codex`。先跑 `openspec list --json` 看 root；root 为 null 时先问用户是否初始化，不要擅自创建。
- 7 个 `openspec-*` 技能由 harness 安装到 `~/.codex/skills/`，不用另装；完整流程见 harness 的 `rules/openspec.md`。
- 接入 OpenSpec 不改变黑盒入口规则：harness 自测用新 DSH 会话，其他项目从各自 Agent 的正常入口验收。

## AI 行为黑盒

- acceptor 从目标 Agent 的正常产品入口手动逐轮互动；测试 harness 本身用安装并核对后的新 DSH 会话，其他项目不通过 DSH 代测。
- 记录普通提示、可观察的工具/上下文/状态、结果和限制，不要求私有思维链；本平台的 reviewer 只看代码，子代理记录不能代替真实入口互动。

## 子代理

- 审查者和验收者用 Codex 的子代理功能创建，不带父对话上下文（例如 `fork_turns="none"`），其余按 `review` 手册。
- 有返工或复查时优先续聊原代理，不每轮新建；原代理不可用（被停掉、线程不足、续聊失败）时按交接包换人：方案摘要、已通过结论、上一轮问题清单、`git diff` 范围，并在 `progress.md` 写明换人原因。
- 代理名称用方案角色表的编号（“职责-对象”的小写连字符，例如 `impl-backend`、`reviewer`），换人用 `-2` 后缀。
- 没有子代理能力时，在汇报里写明“本次审查由同一助手完成，独立性不足”。
