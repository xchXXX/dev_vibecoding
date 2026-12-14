---
name: openspec-workflow
description: 新功能或行为变更开始前使用：先用 OpenSpec 的 explore/propose 把需求、验收场景、技术设计写成变更提案，和用户讨论确认后再写施工方案；也用于项目首次 OpenSpec 初始化和归档。bug 修复、错字、纯样式等小改不用。
---

# 先规格、后方案

触发条件见 harness 守则里的 OpenSpec 短规则；完整工作流见 harness 的 `rules/openspec.md`（`<HARNESS_ROOT>/rules/openspec.md`，实际路径见入口文件里的 harness 目录）。

## 步骤

1. **判断 OpenSpec 根**：跑 `openspec list --json` 看 `root`。`root` 为 null 时退出码是 1，属正常，读 JSON；是对象就直接用；是 null 就先问用户是否在项目根执行 `openspec init --tools dsh|claude|codex`（按当前平台），不要擅自创建。由本技能/守则的 OpenSpec 触发发起的流程按“用户显式要求 OpenSpec”处理，不要因为上游 propose 技能里的 auto-selected 分支退回普通模式。
2. **先讨论（默认；用户说“直接出提案”才跳过）**：用 `openspec-explore` 问清关键问题、给 2–3 个方案/取舍和推荐，等用户确认；只讨论、读代码、比较方案，默认不写代码、不落文件。只有用户明确要求把结论记下来并确认范围后，才写变更产物（与上游 explore 技能一致）。
3. **确认后生成提案**：用 `openspec-propose <kebab-变更名>` 生成 `proposal.md`、`specs/`、`design.md`、`tasks.md`。提案是批准前的需求讨论产物，不登记 task.py、不算施工。
4. **讨论确认**：和用户逐条过场景与设计；场景只有标题、没有编号，引用时写“变更名 + 场景标题”。确认前不写代码、不写施工方案。
5. **写施工方案**：按项目流程写 `docs/tasks/<任务号>/plan.md`；改造要点和验收点引用变更名 + 场景标题，不抄需求。
6. **施工**：先改实现契约/设计文档（contract/design），再改代码；更新 `progress.md`；`tasks.md` 推荐每完成一条随手勾，一口气做完也可以最后统一勾，但登记 `implemented` 前必须全部勾完。
7. **审查与验收**：独立审查查范围、遗漏、自相矛盾、specs 与 contract/design 是否重复；独立验收做黑盒验收，只从外部按验收点复现；两者都检查 `tasks.md` 是否全勾。
8. **归档**：确认 `tasks.md` 全勾、验收通过后 `openspec archive <变更名>`，行为并进 `openspec/specs/`；同步稳定结论到 `docs/modules`，最后登记任务完成。

## 边界

- 行为与验收场景只写在 OpenSpec specs（变更期间在 `openspec/changes/<变更名>/specs/`，归档合并到 `openspec/specs/`）；接口、字段、错误码只在 `docs/modules/*/contract`；长期设计只在 `docs/modules/*/design`。
- `plan.md` 只写施工组织，引用变更，不重复需求。
- 实施子代理已有对应变更、或已批准方案引用了变更时，直接按方案施工，不再要求确认；接入 OpenSpec 之前已批准的任务按原计划收尾。
- 不修改 `openspec/` 里自动生成的技能；项目内升级用 `openspec update`（它不会刷新本技能）。6 个生成技能随 harness 安装在 `skills/openspec-*`；升级 OpenSpec 后按 `rules/openspec.md` 的“维护/升级”同步。
- 归档只能在独立验收通过之后，不能顺手提前归档。
