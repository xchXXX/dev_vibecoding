# DeepSeek Harness 平台附录

只在 DeepSeek Harness（dsh）上加载。harness 所在位置：`<HARNESS_ROOT>`（安装时写入实际路径）。

## 已知限制

DeepSeek Harness 没有拦截器（hook），守则里的“强推前必须确认”“只改范围内文件”“方案批准前不改文件”等在这里只是提醒，不是强制。改文件前先运行 `task.py status <任务目录>` 确认已经登记到可以改动的阶段；做强推这类操作前自己对照守则检查一遍。

## 入口与技能

- 守则入口是用户目录下 `.dsh/AGENTS.md`，技能在 `.dsh/skills/`，由安装器统一安装；不要手工改这些副本，要改就改 harness 仓库后重新安装。
- 技能目录只扫描一层：每个技能的 `SKILL.md` 在技能文件夹顶层，`references/`、`scripts/` 随技能一起用。

## OpenSpec

- 项目首次接入：在项目根跑 `openspec init --tools dsh`。先跑 `openspec list --json` 看 root；root 为 null 时先问用户是否初始化，不要擅自创建。
- 7 个 `openspec-*` 技能由 harness 安装到 `.dsh/skills/`，不用另装；完整流程见 harness 的 `rules/openspec.md`。

## 运行命令

- Windows 与 WSL 的分工和路径规则见 `rules/windows-wsl.md`。
- 系统里不一定能直接找到 `python3`。守则里的 `task.py …` 写成 `<解释器> <HARNESS_ROOT>/tools/task.py …` 运行；技能里写的 `<python>` 换成同一个解释器。解释器以宿主 `load_workspace_dependencies` 返回的路径为准；拿不到时依次试 `python3`、`python`、`py -3`，都找不到就报告，不要换平台绕过。
- 受限沙箱里外部命令或调用 WSL 被拒绝时，按宿主的方式申请提升权限后再执行；如实报告结果，不把失败说成成功。
- 不要为 DeepSeek Harness 设置全局 `CODEX_HOME`，以免影响 Codex 的安装和登录。

## AI 行为黑盒测试

- 验收由独立 `acceptor` 通过目标 Agent 的正常产品入口手动逐轮互动，只给普通业务提示，不展示规则、验收标准或期望动作。测试本 harness 时用全新的 DSH 会话；其他项目用自己的 Agent 入口，不以 DSH 代测。
- 不用脚本发送提示、驱动对话或替代人工互动。记录提示原文、可观察的工具/上下文/状态、产物、逐项结论和限制；不要求私有思维链。环境不可用（新会话起不来、加载不到新规则）记“无法验证/待用户”，不登记 done。
- 轨迹停滞时，acceptor 先诊断环境限制或行为缺陷；范围内问题交原实现者在当前任务修，通过受影响测试和代码复查后，由原 acceptor 在干净的新会话复验，细则见 `review` 手册。
- 测试前先从仓库重新安装到测试用 `~/.dsh`，用 `evals/dsh-blackbox/verify-harness.ps1` 核对 `AGENTS.md`、`harness/`、`skills/` 与仓库一致并记录指纹；不一致不得开测。
- 被测试项目放**匿名临时目录**：路径和项目内容不得出现 `blind`、`test`、`eval`、`scenario`、场景名等测试身份字样，各场景放不同父目录；`run.ps1` 会拒绝带这些字样的项目路径。

## 持久角色（子代理）

- 需要复查或返工的任务用宿主提供的持久 teammate：同一角色在任务内 `spawn_teammate` 只建一次，后续继续用原 agentId（`send_message` 续聊），不重建；复查、返工都发回原代理。只有原代理不可用时才用 `-2` 换人，并在 `progress.md` 写原因和交接。单轮可以只用一次性子代理。
- `spawn_teammate` 的名称等于方案角色表编号（“职责-对象”的小写连字符，例如 `impl-backend`、`reviewer`），同一代理跨多轮时名字保持不变。headless 的 `subagent` 没有 name 参数，只能拿 description/label 和自动 UUID：`progress.md` 记“角色编号 + agentId + label”，不拿 UUID 或角色编号冒充实际名；换代理用 `-2` 后缀，并在 `progress.md` 写原因。
- 派发前用 `task.py steps ready <任务目录>` 查依赖就绪，再用 `steps start` 登记角色/agentId；完成交付时用 `steps complete` 附证据。工具自动更新状态并把步骤事件写入 `progress.md`，无需重复派发台账。测试先 `test-run claim`，仅 `should_run:true` 才执行并 `finish`；active 等当前 owner，`input_changed:true` 时完成后重新 claim，reused 引用结果，工具自动记录输入指纹。旧任务无新版步骤 ID 表时只用 `status/check`，不可调用步骤派发命令。任务板只是提示，不是锁。
- `inactive` 只表示当前没有在跑，不代表任务失败或完成；用 `list_agents` 看状态，需要它继续就 `send_message`。teammate 不能自己再扇出子代理；需要加人手交给 Lead。
- Lead 不把实现任务交给新代理替代原实现者：返工回原实现者，复查回原审查者。
- 隔夜或会话重建后原 teammate 不可用时，按交接包重建：方案摘要、已通过结论、上一轮问题清单、`git diff` 范围，写明换人原因。
- 没有 hook：改文件前自己跑 `task.py status`/`task.py check`；**有角色表时，全部实现完成后必须**跑 `task.py scope <任务目录> <改动路径...>`，把输出（路径→角色）记进 `progress.md`；没有角色表时记“无角色表，scope 不适用”，不因此判不通过；做不到物理拦截。
- 没有子代理能力时，在汇报里写明“本次审查由同一助手完成，独立性不足”。
