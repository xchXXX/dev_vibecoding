# 验收记录：长任务协作：固定角色、审查闭环与测试门禁

由独立验收者（acceptor，未参与实施）填写。结论只用：通过 / 不通过 / 无法验证 / 待验 / 待用户。

| 编号 | 结论 | 证据 | 遗留问题 |
|---|---|---|---|
| AC-01 | 通过 | 干净临时项目实测：multi-batch regular 中 review pass 后跳 batch 直接 implementation 被拒（exit 1）；登记 batch 后 implemented/review/acceptance/done 均成功；单批 regular 不要求 batch；GTO batch 行为不变。日志 `.tmp/accept/ac01.log`、`ac02.log` | 无 |
| AC-02 | 通过 | GTO 空角色表 plan-ready/check 被拒（exit 1，提示补表）；agent1/helper 被拒并给“职责-对象”提示；子代理-a 被拒并给小写连字符提示；步骤 owner 未登记被拒；合法角色表通过；regular 无角色表通过。日志 `ac02.log` | 无 |
| AC-03 | 通过 | `core/tools/task.py`→impl-tool(0)；`modules/sfe-core/domain/x.py`→impl-backend(0，目录不带 `/` 按实际目录匹配)；`modules/web/frontend/app.tsx`→impl-web(0)；`modules/web/src/board.tsx`→未归属(1)；无角色表任务提示先补表(1)。日志 `ac03.log` | 无 |
| AC-04 | 通过 | 安装产物核对：必须修带失败测试、实现者不得改测试、测试归审查者、复审确认未改、Claude 只读时 Lead 保存 + acceptor 跑红/绿 | 语义覆盖而非逐字：安装文本未逐字出现“复验跑同一测试”，以“测试归审查者所有 + 复审复读确认未改 + acceptor 跑红/绿”表达 |
| AC-05 | 通过 | 安装产物核对：第 1 轮分类、第 2 轮起不新增阻塞项、P2 冻结、pass 说明写“必须修 0 条，建议修 N 条” | 无 |
| AC-06 | 通过 | 安装产物核对：全量只在最终验收前和共享契约批次收口跑；其余批次只跑子集；不设开工基线；方案里写明门禁点 | 无 |
| AC-07 | 通过 | 安装产物核对：同命令同版本只跑一次、记录命令/版本/结果、代码变作废、审查者只跑复现、全量由主协调者跑、验收不重跑 | 无 |
| AC-08 | 通过 | 安装产物核对：多批/多轮建一次并续聊、记录身份、单批单轮可一次性、换人交接包、DSH 隔夜重建、名称=角色编号、`-2` 换人；review 手册与 DSH/Claude/Codex 附录一致 | 只核对文本，未做跨平台真实会话续聊行为验证 |
| AC-09 | 通过 | 安装产物核对 levels/progress：done 后行为改动新建 tiny/regular；tiny 跑测试并登记、不强制独立验收；旧任务不追加。行为触发：done 后再登 implemented 被拒（exit 1，“新改动请新建任务”）。日志 `ac09-trigger.log` | 无 |
| AC-10 | 通过 | 安装产物核对 review 验收循环：按 AC 黑盒验证、记录结论/证据/限制、核对全量证据不重跑、失败回原实现者和原验收者复验；acceptance 模板同口径 | 无 |
| AC-11 | 通过 | 第 1 轮发现缺“测试锁行为/契约、不锁内部展示步骤”，返工后重装复验：`harness/templates/plan-writing.md` 已写“测试锁用户可见行为或已冻结的契约……不锁内部展示步骤、手写计数或实现细节”，并保留单一真源；其余四项仍在；重装产物与仓库哈希一致；install.py check 复跑通过 | 无（第 1 轮不通过项已修复并复验） |
| AC-12 | 通过 | install.py check 通过；全量证据 `.tmp/impl-r2-full-final.txt`（Ran 125 tests OK，mtime 晚于产品文件；抽查 `test_scope_command` 单跑 OK，未重跑全量）；干净安装 AGENTS.md 含 batch/角色表/scope/全量门禁/同命令只跑一次/done 后新任务/持久角色/无 hook，skills 4 个完整、无 hooks 产物；`add-ddd-workflow` 仍 waiting-approval 且无实施改动可覆盖 | 模拟考 13 题已执行，但 Claude OAuth 会话过期，13 题全部“助手没跑起来、无法验证”（`.tmp/evals/results-20261117-044250.md`），不是代码失败；不计为模拟考通过 |

## 轮次

- 第 1 轮：2026-11-17，独立黑盒验收。AC-01/02/03/04-10 通过；AC-11 不通过（缺“测试锁行为/契约、不锁内部展示步骤”）；AC-12 其他证据通过，模拟考因 Claude OAuth 过期无法验证。总体不通过，交原实现者修 AC-11。
- 第 2 轮：2026-11-17，AC-11 返工后复验。重装 `.tmp/accept-dsh` 并核对安装产物，AC-11 通过；其余 AC 保留第 1 轮结论；AC-12 模拟考限制已记录。总体改为通过。

## 环境与口径

- 项目根 `D:\prj\harnesss\dev_vibecoding`；Windows；Python 3.12；`PYTHONUTF8=1`。
- 干净临时项目 `.tmp/accept-project/`；干净安装 `.tmp/accept-dsh/`（`install.py install --platform dsh --target`，真实安装，不是 dry-run）；另装 `.tmp/accept-claude`/`.tmp/accept-codex` 只核对平台附录。
- 验收者不读仓库源码判断实现，只通过安装后的 `AGENTS.md`、`skills/`、`harness/`、`task.py` 命令输出和生成文件判定；日志与中期/最终报告在 `.tmp/accept/`。
- 未重跑全量单元测试（采用 Lead 证据 125 OK）；模拟考已执行但环境登录过期，无法验证；未安装到真实 `~/.dsh`。

## 遗留问题（不阻塞验收）

- P2 冻结（不阻塞）：R-1 `flows/gto.md` 缺“登记 batch”节点；R-2 全量执行人“可委托代跑”措辞不统一；R-3 红测试执行人 spec/design 与手册措辞未完全同步；R-4 regular 无角色表时文字比行为严；R-5 只读审查者测试全文落盘路径未写死 + AC-09 在批准后由 bugfix 改为 progress 模板（范围澄清，未改行为）。
- P2 移交：以上 P2 及 P2-5 已移交 `docs/tasks/20261117-blackbox-ai-trajectory` 修复；AI 行为黑盒轨迹测试也在该任务补做（本任务当时只有安装产物/文本验收，没有真实 AI 轨迹证据）。
- 模拟考 13 题因 Claude OAuth 过期未获有效结果；环境恢复后可按 `.tmp/evals/results-20261117-044250.md` 的同一范围重跑。
- AC-04 为语义覆盖；AC-08 只核对文本，未做跨平台真实会话续聊验证。

## 总体结论

**通过（可归档）。** AC-01～AC-12 全部通过；AC-11 第 1 轮不通过项已修复并复验；AC-12 的模拟考限制已按方案注明，不冒充通过。P2 冻结项和上述限制不阻塞归档，留给后续任务或用户决定。
