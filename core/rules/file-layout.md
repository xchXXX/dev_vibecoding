# 文件放在哪里

这是跨项目的默认目录分工。项目有自己的约定时，以项目的为准，但要在项目 `AGENTS.md`/`CLAUDE.md` 里写明。

| 放什么 | 放哪里 |
|---|---|
| 正式业务代码（普通项目） | `modules/<模块名>/`，模块内按职责分（如 `domain/`、`api/`、`jobs/`），不按语言分 |
| 正式业务代码（采用 DDD 的项目） | `contexts/<上下文名>/`，目录名用业务能力名（如 `sales`、`fulfillment`、`billing`），不用实体名、技术名或编号 |
| DDD 项目的领域文档 | `docs/domain/`：`scenarios.md`（业务场景）、`contexts.md`（边界）、`invariants.md`（不变量） |
| DDD 项目的模块地图 | `docs/contexts/map.md`：每个上下文一行，写路径、入口、依赖谁、负责什么 |
| 模块长期文档 | `docs/modules/<模块名>/`：`contract/`（接口、字段、配置格式）、`design/`（流程、设计决定）、`delivery/`（怎么运行、部署、排障） |
| 每个任务的方案、进度、验收 | `docs/tasks/<任务号>/`（由阶段登记工具创建，见《任务分级与施工流程》） |
| 项目术语表 | `docs/glossary.md` |
| 已知问题和踩过的坑 | `docs/known-issues.md` |
| 测试固定数据 | `tests/fixtures/<模块名>/`，只放冻结的测试数据 |
| 项目配置 | `config/`；AI 协作相关的放 `config/ai/`；本机覆盖放 `config/local/` |
| 单次任务临时文件 | `.tmp/<任务号>/`，仅由 `lead` 在审验全过后、`done` 前删一次性探针/调试脚本和临时项目副本/空目录；日志、快照、安装包、录屏截图音频与缓存保留并在汇报列路径 |
| 长期共享环境与缓存 | `.tmp/<模块名>/`（如 `.venv`、下载缓存，跨任务复用不随单任务删） |
| 留档非正式生成物 | `.artifacts/<任务号或模块>/` |
| 试验性代码 | `modules/arch-poc/`，产物放 `modules/arch-poc/debug/out/` |
| 服务器运维资料 | `ops/`（见 `project-ops` 手册） |

## 采用 DDD 的项目

采用领域驱动设计（DDD，用写清楚的业务规则和边界来组织代码的做法）的项目，业务代码放 `contexts/` 下，一个上下文一个目录。上下文内部按 `domain/`（业务规则）、`application/`（编排）、`infrastructure/`（数据库、外部调用）、`api/`（对外入口）分；对外只暴露 `api/`，跨上下文只调对方的 `api/`，不引用对方其他目录；依赖方向从外向内，`domain/` 不依赖其他层。

不设 `shared/`、`common/` 这类无主目录：多处都可能用到的代码，归到真正负责它的上下文，由它通过 `api/` 暴露。

## 必须做到

- `.tmp/`、`.artifacts/`、`config/local/`、`*.local.*`、`.env` 加进 `.gitignore`。
- `docs/`、`tests/fixtures/`、正式模块目录不能放临时文件和一次性输出。
- 配置模板用 `*.example.*`，真实值和密钥放本机文件或环境变量，不进 Git。
- 长期有效的接口和设计说明放 `docs/modules/`，不能只留在任务目录里；什么时候改见《任务分级与施工流程》“文档先行”。
- 任务返工、验收中或暂停时不动 `.tmp/<任务号>/`；仅由 `lead` 在审验全过后、`done` 前按“删脚本与临时副本、留日志快照包媒体环境并汇报”清理。
