# 本仓库

这是 harness 的源码仓库。通用守则由安装后的全局入口提供，这里只补充本仓库自己的约定。

- 改规则、手册、模板时，按 `README.md` 的“改规则的约定”执行；不要改 `archive/`，那里是只读历史。
- 改完至少跑：`python3 install.py check`、`python3 -m unittest discover -s tests`；改了 project-ops 再跑 `python3 -m unittest discover -s skills/project-ops/tests`。
- 改了规则、手册、钩子或安装器，按 `README.md` “改规则的约定”第 5 条只重跑受影响的模拟考（需要已登录的 `claude` 命令，会产生少量费用）。
- 在本仓库测试安装时，用 `--target` 指向 `.tmp/` 下的临时目录，不要直接装到真实的 `~/.claude` 或 `~/.codex`，除非用户明确要求切换。
- 改了规则、手册、模板后，用本地 dsh 跑一次无提示黑盒（只给普通业务提示，不给规则和期望动作），轨迹和产物留档当验收证据，判定交给独立 acceptor。稳定入口（本机已装 DSH，仓库根有未跟踪的 `api.txt`）：
  1. key 只读进环境变量，不打印、不写进文件或命令行参数：`$env:DEEPSEEK_API_KEY = (Get-Content api.txt -Raw).Trim()`。
  2. 起会话：`& 'D:\deepseek_harness\DeepSeek Harness.exe' 'D:\deepseek_harness\resources\app.asar\dsh\node_modules\@deepseek-ai\dsh\lib\bin.js' headless --json --permission-mode workspace-write -- "<普通提示>"`；输出是 JSONL，从 `type=session` 行取会话 id。
  3. 逐轮互动：同样的命令加 `--session-id <id>` 发下一句普通提示，每句由人决定，不用循环脚本。
  4. 被测试项目放仓库外、用匿名普通项目名；轨迹文件放项目外的独立目录，不要放项目父目录（否则模型容易识破评测）。
  5. 项目报“沙箱给工作区授权被拒绝”时，用 skill `diagnose-windows-sandbox-acl` 对项目目录跑一次（有备份和回滚命令）。
  6. 跑 `tests/test_harness.py` 不要带 `-X utf8`、不要设 `PYTHONIOENCODING`（安装测试的子进程会假失败）。
  验证通过后按需安装：`python install.py install --platform dsh`、`python install.py install --platform codex`、`python install.py install --platform claude`、`python install.py install --platform antigravity`。这条只管本仓库；其他项目用自己入口里的规矩。
