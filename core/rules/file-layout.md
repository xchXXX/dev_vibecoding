# 文件放在哪里

这是跨项目的默认目录分工。项目有自己的约定时，以项目的为准，但要在项目 `AGENTS.md`/`CLAUDE.md` 里写明。

| 放什么 | 放哪里 |
|---|---|
| 正式业务代码 | `modules/<模块名>/`，模块内按职责分（如 `domain/`、`api/`、`jobs/`），不按语言分 |
| 模块长期文档 | `docs/modules/<模块名>/`：`contract/`（接口、字段、配置格式）、`design/`（流程、设计决定）、`delivery/`（怎么运行、部署、排障） |
| 每个任务的方案、进度、验收 | `docs/tasks/<任务号>/`（由阶段登记工具创建，见《任务分级与施工流程》） |
| 项目术语表 | `docs/glossary.md` |
| 已知问题和踩过的坑 | `docs/known-issues.md` |
| 测试固定数据 | `tests/fixtures/<模块名>/`，只放冻结的测试数据 |
| 项目配置 | `config/`；AI 协作相关的放 `config/ai/`；本机覆盖放 `config/local/` |
| 临时文件 | `.tmp/<模块名>/`，用完清理 |
| 非正式生成物 | `.artifacts/<模块名>/` |
| 试验性代码 | `modules/arch-poc/`，产物放 `modules/arch-poc/debug/out/` |
| 服务器运维资料 | `ops/`（见 `project-ops` 手册） |

## 必须做到

- `.tmp/`、`.artifacts/`、`config/local/`、`*.local.*`、`.env` 加进 `.gitignore`。
- `docs/`、`tests/fixtures/`、正式模块目录不能放临时文件和一次性输出。
- 配置模板用 `*.example.*`，真实值和密钥放本机文件或环境变量，不进 Git。
- 长期有效的接口和设计说明放 `docs/modules/`，不能只留在任务目录里；什么时候改见《任务分级与施工流程》“文档先行”。
- 工具默认把文件写到别处时，用参数或配置把它重定向到上表的位置。
