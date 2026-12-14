# Design

## 单一真源

- 触发条件、豁免、OpenSpec 根判断写在 `core/CONSTITUTION.md` 的短规则里（受 170 行预算约束，只写触发和入口）。
- 执行细节写在 `core/rules/openspec.md`：根判断、explore/propose、批准前产物、plan 引用、tasks.md 勾选、验收后归档。
- `~/.agents/AGENTS.md` 保留为兼容入口，但内容改为“以 harness 规则为准”，避免两份规则分叉。

## 技能

- 把 `~/.dsh/skills/openspec-{workflow,explore,propose,apply-change,archive-change,sync-specs,update-change}` 复制进 harness `skills/`。
- 生成的 6 个技能是 OpenSpec 自带内容，保持原样；`openspec-workflow` 改为引用 `<HARNESS_ROOT>/rules/openspec.md`，不写 `~/.dsh` 私有路径。
- `install.py` 已经复制 `skills/` 下所有目录，不需要新增映射；只在检查/测试里增加“三个平台安装后 7 个技能都在”的断言。

## 平台初始化

- 规则要求：功能/行为变更先 `openspec list --json`；`root` 为 null 时问用户是否初始化。
- 平台工具名：DSH `--tools dsh`、Claude `--tools claude`、Codex `--tools codex`；用户明确不用 OpenSpec 时按豁免继续。
- 不在项目里擅自 `openspec init`。

## 兼容与风险

- 已有 `openspec/` 项目：直接读取现有 root，不重建。
- 已批准的历史任务/实施子代理已有变更引用：按原规则直接施工，不重复确认。
- 旧 `.agents/AGENTS.md` 若仍被 DSH 加载，内容与 harness 规则一致；不依赖它作为 Codex/Claude 的加载入口。
- 技能是 vendored 副本，OpenSpec 升级时需要同步；在 `rules/openspec.md` 维护里写升级步骤。

## 验收

- 安装产物：三平台 `harness/rules/openspec.md`、`skills/openspec-*` 顺序一致；`install.py check`、unittest 通过。
- 行为：新的 DSH 会话在无 OpenSpec 的项目里被要求加功能时，先问是否初始化/走 OpenSpec；新 Codex 会话同样加载触发规则（平台 smoke）。
- 黑盒：只给业务提示，不提示规则；由独立判定人看轨迹。
