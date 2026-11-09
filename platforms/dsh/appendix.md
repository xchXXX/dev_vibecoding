# DeepSeek Harness 平台附录

只在 DeepSeek Harness（dsh）上加载。harness 所在位置：`<HARNESS_ROOT>`（安装时写入实际路径）。

## 已知限制

DeepSeek Harness 没有拦截器（hook），守则里的“强推前必须确认”“只改范围内文件”“方案批准前不改文件”等在这里只是提醒，不是强制。改文件前先运行 `task.py status <任务目录>` 确认已经登记到可以改动的阶段；做强推这类操作前自己对照守则检查一遍。

## 入口与技能

- 守则入口是用户目录下 `.dsh/AGENTS.md`，技能在 `.dsh/skills/`，由安装器统一安装；不要手工改这些副本，要改就改 harness 仓库后重新安装。
- 技能目录只扫描一层：每个技能的 `SKILL.md` 在技能文件夹顶层，`references/`、`scripts/` 随技能一起用。

## 运行命令

- Windows 与 WSL 的分工和路径规则见 `rules/windows-wsl.md`。
- 系统里不一定能直接找到 `python3`。守则里的 `task.py …` 写成 `<解释器> <HARNESS_ROOT>/tools/task.py …` 运行；技能里写的 `<python>` 换成同一个解释器。解释器以宿主 `load_workspace_dependencies` 返回的路径为准；拿不到时依次试 `python3`、`python`、`py -3`，都找不到就报告，不要换平台绕过。
- 受限沙箱里外部命令或调用 WSL 被拒绝时，按宿主的方式申请提升权限后再执行；如实报告结果，不把失败说成成功。
- 不要为 DeepSeek Harness 设置全局 `CODEX_HOME`，以免影响 Codex 的安装和登录。

## 子代理

审查者和验收者用宿主提供的子代理功能创建，不带父对话上下文，其余按 `review` 手册。没有子代理能力时，在汇报里写明“本次审查由同一助手完成，独立性不足”。
