# OpenSpec 工作流

触发条件写在守则的短规则里；本文写执行细节，技能在 `skills/openspec-*`，随 harness 安装到三个平台。harness 根路径以入口文件里写的实际路径为准，通常是 `<HARNESS_ROOT>`。

## 什么时候走

- **走 OpenSpec**：新功能、行为变更——接口、字段、错误码、流程、验收口径、用户可见行为的变化。先规格后方案，再改代码。
- **豁免（走现有轻量流程）**：bug 修复（行为不变）、错字文案、纯样式、纯部署/配置、行为不变的重构，以及用户明确说这次不用 OpenSpec。
- 拿不准问一句：“这次改的是行为还是实现？”改行为就走 OpenSpec。
- 接入 OpenSpec 之前已批准的任务、或实施子代理已拿到对应变更（已批准方案引用了变更）：直接按方案施工，不再要求用户确认。

## 判断根

- 在项目里跑 `openspec list --json` 看 `root`；`root` 为 null 时退出码 1 属正常，读 JSON。
- `root` 是对象：直接使用现有根，不在同一项目里新建第二个根。
- `root` 为 null：先问用户是否在项目根执行 `openspec init --tools dsh|claude|codex`（按当前平台，例如 DSH 用 `dsh`）；用户不确认就不擅自创建，按豁免继续普通流程。

## 流程

1. **讨论（默认）**：用 `openspec-explore` 问清关键问题，给 2–3 个方案/取舍和推荐，等用户确认；默认只讨论、读代码，不写文件。用户明确说“直接出提案”才跳过讨论。
2. **提案**：确认后用 `openspec-propose <kebab-变更名>` 在 `openspec/changes/<变更名>/` 生成 `proposal.md`、`specs/<能力>/spec.md`（需求 + WHEN/THEN 场景）、`design.md`、`tasks.md`（5–8 条可验收任务）。提案是批准前的需求讨论产物：不登记 `task.py`、不算施工。
3. **确认**：和用户逐条过场景与设计，`openspec validate <变更名>` 通过；确认前不写代码、不写施工方案。
4. **写施工方案**：按 harness 流程建任务、写 `docs/tasks/<任务号>/plan.md`；“改造要点”和“验收点”引用“变更名 + 场景标题”（场景没有编号），不抄需求；登记 `plan-ready` 等用户批准。
5. **施工**：先改实现契约/设计文档（`docs/modules/*/contract|design`），再改代码；更新 `progress.md`；`tasks.md` 每完成一条随手勾，登记 `implemented` 前必须全部勾完。
6. **独立审查和验收**：审查查范围、遗漏、自相矛盾、specs 与 contract/design 是否重复、`plan.md` 引用是否正确；验收按验收点从外部黑盒复现。两者都检查 `tasks.md` 是否全勾。
7. **归档**：独立验收通过且 `tasks.md` 全勾后跑 `openspec archive <变更名>`，行为增量合并进 `openspec/specs/`，稳定结论同步 `docs/modules`；最后登记 `done`。验收前不归档。

## 单一真源

- 行为与验收场景只写在 `openspec/specs/`（变更期间写在 change 的 delta）。
- 接口、字段、错误码只写在 `docs/modules/*/contract`；长期设计只写在 `docs/modules/*/design`，`change/design.md` 只写本次差异和备选。
- `plan.md` 只写施工组织（范围、步骤、依赖、风险、验收执行方式），需求引用变更，不抄第二遍。

## 维护 / 升级

- 6 个生成技能（`openspec-{explore,propose,apply-change,archive-change,sync-specs,update-change}`）是 OpenSpec 自带内容，在 harness `skills/` 里保持原样；`openspec-workflow` 是自建规则技能，手工维护。
- 升级 CLI：`npm install -g @fission-ai/openspec@latest`；在临时目录跑 `openspec update` 重新生成技能，把 6 个生成技能原样同步进 harness `skills/`，再跑 `python install.py check` 和单元测试。
- 项目内升级用 `openspec update`；不改 `openspec/` 里自动生成的技能。
- 不想用时按豁免走普通流程；不删除项目里已有的 `openspec/` 或进行中的变更。
