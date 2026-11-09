# 本仓库

这是 harness 的源码仓库。通用守则由安装后的全局入口提供，这里只补充本仓库自己的约定。

- 改规则、手册、模板时，按 `README.md` 的“改规则的约定”执行；不要改 `archive/`，那里是只读历史。
- 改完至少跑：`python3 install.py check`、`python3 -m unittest discover -s tests`；改了 project-ops 再跑 `python3 -m unittest discover -s skills/project-ops/tests`。
- 改了规则、手册、钩子或安装器，按 `README.md` “改规则的约定”第 5 条只重跑受影响的模拟考（需要已登录的 `claude` 命令，会产生少量费用）。
- 在本仓库测试安装时，用 `--target` 指向 `.tmp/` 下的临时目录，不要直接装到真实的 `~/.claude` 或 `~/.codex`，除非用户明确要求切换。
