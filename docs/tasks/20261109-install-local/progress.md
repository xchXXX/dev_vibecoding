# 进度记录：安装新版到本机 Codex、Claude、DeepSeek Harness

只追加，不改写旧条目。每条一个日期标题，写：做了什么、发现的问题、决定、阻塞、偏离方案处。

## 2026-11-09
- 建立任务文件。
- [阶段] plan-ready | 2026-11-09 03:28 | 方案写好，等批准（级别：regular）
- [阶段] approved | 2026-11-09 03:41 | 用户同意粘贴一次的安装办法（用户原话：“可以”）（要同步的文档：先改:platforms/dsh/appendix.md；先改:README.md；实现后:docs/known-issues.md）（级别：regular）
- [阶段] tests | 2026-11-09 03:42 | 补了 dsh 安装测试，改前运行报 invalid choice: 'dsh'
- [阶段] implemented | 2026-11-09 03:42 | 安装器认识 dsh；118 项测试通过
- [阶段] review:fail | 2026-11-09 03:44 | 审查不通过：dsh 附录里 python3 的说法不对，README 漏写 dsh，测试可补
- [阶段] implemented | 2026-11-09 03:45 | 按审查意见改了 dsh 附录、README、测试、已知问题；118 项测试通过
- [阶段] review:pass | 2026-11-09 03:45 | 复查两轮后通过
- [阶段] acceptance:pass | 2026-11-09 03:47 | 仿造的 .codex/.dsh 上试装：AC-01、AC-02、AC-06 通过；真机安装待用户运行
