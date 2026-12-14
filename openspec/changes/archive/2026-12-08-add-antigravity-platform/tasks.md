# Tasks

## 1. Antigravity 平台附录与安装器支持

- [x] 1.1 新增 `platforms/antigravity/appendix.md`（说明无拦截器、全局目录 `~/.gemini/config`、`openspec init --tools antigravity`、内置 `research` / `self` 子代理与 `send_message` 续聊约定），运行 `python install.py check` 验证无日期及引用违规
- [x] 1.2 在 `install.py` 的 `PLATFORM` 中新增 `antigravity`（默认目标 `~/.gemini/config`、入口 `AGENTS.md`），并在临时目录运行 `--platform antigravity --dry-run` 与实际安装验证目录结构平铺且不生成 `GEMINI.md` 或 `plugin.json`
- [x] 1.3 在 `install.py` 中实现 `antigravity` 相邻全局规则文件重复 harness 标记检测与 `24,000` 字节单文件上限检查（`check` 与 `install` 双重把关），并在 `tests/test_harness.py` 补齐 `antigravity` 安装、防重复拦截与超字节预算单测后运行 `python -m unittest tests.test_harness -q` 验证通过
- [x] 1.4 同步更新 `README.md` 与 `AGENTS.md` 中的 Antigravity 安装命令及说明（保持 `core/` 与 `skills/` 通用文件零改动），确认 `git diff core/ skills/` 输出为空

## 2. 集成校验与本机环境安装验证

- [x] 2.1 运行 `python install.py check` 与顶层单元测试 `python -m unittest discover -s tests -q`，确认全部通过且既有 `claude`、`codex`、`dsh` 用例零回归
- [x] 2.2 执行 `python install.py install --platform antigravity` 安装到本机 `~/.gemini/config`，并核对产物指纹、单文件字节数 `< 24000` 以及 Antigravity 语言服务规则/技能发现列表中无重复 `.md` 注入

## Workflow follow-up

- 完成独立代码审查（`reviewer`）与独立验收（`acceptor`）且上述任务全部勾选后，执行 `openspec archive add-antigravity-platform` 归档变更并登记 `task.py stage ... done`。
