---
level: tiny
status: done
created: 2026-12-01
---

# 把 DSH 稳定测试入口写进仓库 AGENTS.md

## 一句话建议
把仓库 AGENTS.md 里“用 dsh 新会话跑黑盒、不用 headless、不需要 API key”改成这次实际跑通的做法：用 `api.txt` 的 key 加 `dsh headless --session-id` 逐轮互动，项目放仓库外、轨迹放项目外，遇到沙箱权限问题用 ACL 技能修。

## 改造要点
- 替换 AGENTS.md 第 9 条里“不用 headless 脚本，也不需要 API key”的表述，保留“普通业务提示、判给独立 acceptor、轨迹留档、三平台各装一次”。
- 写清稳定入口的 6 步：
  1. key 只读进环境变量，不打印、不写进文件或命令行：`$env:DEEPSEEK_API_KEY = (Get-Content api.txt -Raw).Trim()`。
  2. 起会话：`& 'D:\deepseek_harness\DeepSeek Harness.exe' 'D:\deepseek_harness\resources\app.asar\dsh\node_modules\@deepseek-ai\dsh\lib\bin.js' headless --json --permission-mode workspace-write -- "<普通提示>"`；输出是 JSONL，从 `type=session` 行取会话 id。
  3. 逐轮互动：`... headless --json --session-id <id> --permission-mode workspace-write -- "<下一句普通提示>"`，每轮由人决定发什么，不用循环脚本。
  4. 被测试项目放仓库外、用匿名普通项目名；轨迹文件放项目外的独立目录，不要放项目父目录（否则模型容易识破评测）。
  5. 项目报“沙箱给工作区授权被拒绝”时，用 skill `diagnose-windows-sandbox-acl` 对项目目录跑一次（有备份和回滚命令）。
  6. 跑 `tests/test_harness.py` 不要带 `-X utf8`、不要设 `PYTHONIOENCODING`（安装测试的子进程会假失败）。

## 验收点
| 编号 | 场景 | 操作 | 期望看到 |
|---|---|---|---|
| AC-01 | 照做能起会话 | 按 AGENTS.md 的步骤起一个会话并用 `--session-id` 续一轮 | 能拿到会话 id、第二轮有回复，key 不出现在输出里 |
| AC-02 | 不写密钥 | 检查 AGENTS.md 内容 | 只有读取 `api.txt` 的命令，没有 key 值 |
| AC-03 | 仓库检查 | 跑 `python install.py check` | 退出 0 |

## 施工流程

标准流程（极小任务）：

```mermaid
flowchart LR
    A[写极简方案] --> B{你批准？}
    B -->|要改| A
    B -->|批准| C[改] --> D[跑测试] --> E[向你汇报]
```

改 `AGENTS.md` → 跑 `python install.py check` → 汇报（纯文档改动，不重装）。
