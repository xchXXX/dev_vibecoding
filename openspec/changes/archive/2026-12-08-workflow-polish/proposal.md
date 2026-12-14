# Proposal: 收尾修复工作流门禁与单轮审验措辞

## Why

上一轮精简工作流落地及在真实业务项目 `company_agent` 实战后，暴露了 6 个收口问题：
1. `task.py` 新增了 `verdict_passed()`，但 `register("done")`、`awaiting-user` 和 `cmd_check` 仍使用精确字符串匹配，导致验收表写 `**通过**` 或 `通过：5/5` 时仍被拒。
2. 删除 `docs`/`tests` 阶段时顺手去掉了对“先改”契约文档的 `stale_docs` 核对，导致契约文档先行失去工具把关。
3. `CONSTITUTION.md` 与 `levels.md` 对“不用方案”极小改动的例外放得过宽，缺少“先陈述并经确认后再改”的边界。
4. `gto` / `review` 手册与模板中“各几轮”“可再登一次 review”等措辞，诱使模型在步骤表里拆出多轮审查/验收步骤；`levels.md` 和两份规格头还留有“分批/多批”旧文字。
5. 实战中 `test-run claim/finish` 被滥用于 `.tmp/` 探针、校验和打包命令，撑爆 `progress.md`；`tiny` 任务偶尔拉起全套回归；`tests/review/` 易留坏测试；常规步骤表拆得过细。
6. `.tmp/` 临时文件缺少按任务号隔离及“只删一次性脚本与临时副本、保留日志快照包和缓存并汇报”的明确删留标准。

## What Changes

1. **接通两处工具门禁**：`task.py` 真正接入 `verdict_passed()` 与 `verdict_text()`，并在 `implemented` 阶段恢复对“先改”文档的 `stale_docs` 核对。
2. **收紧“不用方案”边界与清除“多批”残余**：极小改动免建任务文档前须先陈述改什么和怎么验并经用户确认；清理 `levels.md` 与两份 OpenSpec 规格头部的分批/多批旧文字。
3. **统一单一审验门禁措辞**：明确全任务只设 1 个最终审查步骤和 1 个最终验收步骤，且批准后先改文档直接进施工、不单设文档审核；返工与复查/复验均在门禁内部闭环，不另设新步骤、不重跑全量。
4. **收窄 `test-run`、`tiny` 粒度与临时文件清理边界**：`test-run` 只用于多代理需要复用结果的正式回归或全量门禁；`tiny` 只跑最小核对；常规步骤表建议 3~6 步；`tests/review/` 临时复现不留过期坏测试；单次任务临时文件放 `.tmp/<任务号>/`，由 `lead` 在审验全部通过后、`done` 前仅删一次性脚本和临时副本，日志/快照/包/媒体/环境保留并在汇报列路径。
5. **对齐模拟考 E12 与黑盒指南**：E12 改为“先改接口文档再改实现”；黑盒指南写清用编程任务、优先由 `acceptor` 跑命令行。

## Capabilities

### Modified Capabilities
- `task-registration`: 接通验收结论兼容判断、在 `implemented` 时恢复核对“先改”文档，并更新规格头部与免建档极小改动边界。
- `review-loop`: 明确单一审查与单一验收门禁内部复查/复验不拆新步骤，以及 `tests/review/` 临时复现清理口径。
- `test-gates`: 收窄 `test-run claim/finish` 适用范围与 `tiny` 最小核对粒度。
- `ai-behavior-testing`: 明确本仓库黑盒使用编程任务，优先由 `acceptor` 直接调用 CLI（受限才由 `lead` 原样代发）。
