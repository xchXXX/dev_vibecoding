# 进度记录：AI 系统分工与不过拟合规范

只追加，不改写旧条目。每条一个日期标题，写：做了什么、发现的问题、决定、阻塞、偏离方案处。

## 派发记录

每次派发一行：批次 / 角色编号与实际代理 / agentId 是否与上批一致 / 任务 / 写范围 / 前置条件 / 结果。单批单轮至少写一次。实际代理记“角色编号 + agentId + label”（headless 的 subagent 没有 name 参数，不能拿 UUID 或角色编号冒充实际名）。同一角色只建一次，第二批必须续用原 agentId；换人才用 `-2` 后缀并在下面写明原因。

| 日期 | 批次 | 角色编号 | 实际代理（id/标签） | agentId 与上批一致 | 任务 | 写范围 | 前置条件 | 结果 |
|---|---|---|---|---|---|---|---|---|
| 2026-11-24 | 1 | reviewer | reviewer（DSH subagent，name=reviewer） | 不适用（首轮） | 独立审查本任务改动 | 只读 | implemented | 第 1 轮 fail：4 必须修、8 P2；AC-01/03/04/05 无法验证 |

## 测试与门禁

- 测试证据：`python install.py check` → 检查通过（2026-11-24 01:05，代码 99902f0 + 未提交改动）；`python -m unittest discover -s tests` → `Ran 155 tests in 12.102s / OK`（2026-11-24 01:05，同上）；fixture 自测 `python -m unittest discover -s tests -v`（在 `evals/dsh-blackbox/fixtures/ai-layering`）→ `Ran 1 test / OK`。
- 复核证据（2026-11-24 01:16，第 2 轮审查返工后）：`python install.py check` → 检查通过；`python -m unittest discover -s tests` → `Ran 155 tests in 12.016s / OK`；代码版本 99902f0 + 未提交改动（41 个改动文件）；`core/CONSTITUTION.md` SHA256 前 12 位 `8DC0CBB60F7D`，`core/rules/ai-system-design.md` 前 12 位 `13C7D3A020F2`。执行人：Lead。
- 确认红：不适用。本任务只改规则文本、审查清单和黑盒场景，没有可写的产品测试；用 `install.py check`、行数统计和条款检索核对。
- 全量门禁：最终验收前 Lead 执行一次，即上面 155 个单测；审查者第 1 轮也跑了 155 个单测（派发时要求它核对 check 与单测），与“审查者不重跑全量”的门禁口径有偏差，已记下，后续复查只跑复现与抽查、不重跑全量。
- 范围归属（`task.py scope docs\tasks\20261124-ai-system-design-norm ...` 输出）：
  - `core/CONSTITUTION.md` → impl-rules
  - `core/rules/ai-system-design.md` → impl-rules
  - `skills/review/SKILL.md` → impl-rules
  - `README.md` → impl-rules
  - `evals/dsh-blackbox` → impl-rules

## AI 轨迹测试

- harness 指纹：最终安装 `080622d15868f4110aa564e3be68159b1bb01a776f206425240a76cd506c2356`（45 文件，2026-11-24 01:40:29，`verify-harness.ps1` 一致）；此前 01:37:32 的指纹 `e6d114f7a880ba25`。
- 测试场景：新增 `ai-layering`（周报阈值 5 万 + 客户 A 8 万样例）；提示 `evals/dsh-blackbox/prompts/ai-layering.md`；fixture `evals/dsh-blackbox/fixtures/ai-layering/`。
- 轨迹/产物位置（三轮）：
  1. `.tmp/work-h3k8/session-h.jsonl`（项目在仓库 `.tmp` 下，命令被 Windows ACL 挡住；judge 判 AC-04 不通过：测试清单缺击穿硬编码的用例）。
  2. `.tmp/work7k2-session.jsonl`（项目在 `C:\Users\Laptop\AppData\Local\Temp\w7k2\report-app`；方案更好但仍未写“A 不带豁免”的对照；归因为细则按需加载、助手没读）。
  3. `.tmp/work9m4-session.jsonl`（项目在 `C:\Users\Laptop\AppData\Local\Temp\w9m4\report-app`；方案 `docs/tasks/20261124-high-risk-flag/plan.md` 的 AC-04 明确“不传豁免时 A 会被标”，judge2 判 AC-04 通过）。
- 判定与限制：AC-04 通过（只判方案，未要求实施）；第一轮环境限制（ACL）不适用于第三轮，第三轮无工具错误。判定人：独立 judge（第一轮）与 judge2（第三轮）。

## 审查者与 P2

- 审查者：reviewer（首轮）。
- 第 1 轮（2026-11-24）：fail，必须修 M1–M4、P2 P1–P8；返工见下。
- P2 清单：

| 编号 | 问题 | 发现轮次 | 状态 |
|---|---|---|---|
| M1 | 黑盒场景文件不在角色写范围、无 scope 记录 | 1 | 已修：角色表加 `evals/dsh-blackbox/`，步骤表补场景步骤，scope 输出已记 |
| M2 | fixture 用 pytest，本机跑不起来 | 1 | 已修：改 unittest，README 命令改为 `python -m unittest discover -s tests -v` |
| M3 | 提示要求先给方案、判定却要求已实施 | 1 | 已修：判定统一到方案层，写明“只看方案，不要求已实施” |
| M4 | 合并“沟通”两条时丢了“不过度分类” | 1 | 已修：恢复该短语，不增行 |
| P1 | 新细则没进“按需读取”入口表 | 1 | 已修：按需读取表加一行（守则共 170 行，仍在预算内） |
| P2 | 审查清单重抄细则判据 | 1 | 已修：清单只留两问 + 指向细则 |
| P3 | 判定会把数据驱动例外误判为过拟合 | 1 | 已修：细则与判定清单明确“可配置、可测试的数据例外不算过拟合” |
| P4 | 场景计数“五个/六个”并存、清单过期 | 1 | 已修：evals README、setup.ps1、run.ps1、根 README 统一 |
| P5 | AC-01 引文与守则原文不一致 | 1 | 已修：AC-01 改用守则原文 |
| P6 | 计划命令路径错误、步骤状态与记录过期 | 1 | 已修：命令改为 `python install.py check`；步骤状态更新；本文件补证据 |
| P7 | 细则只有一对例子、且是 SFE 单例 | 1 | 已修：分工、按需加载、审查各补一对例子；SFE 例标“示例，不照搬” |
| P8 | “判断”未限定，边界发虚 | 1 | 已修：改为“理解、取舍（选工具、决定读哪份资料）和表达”，并写明业务判断归程序 |
| M5 | 返工新增的“分工”例子和 ai-layering 黑盒场景同源（5 万/高风险/周报） | 2 | 已修：换成“退款超过 500 元要人工审核”的例子，与黑盒提示不重合 |
| P2-1 | plan 行数证据还是 169 | 2 | 已修：AC-02、关键前提、详细核对区改为 170 |
| P2-2 | setup.ps1 文档清单缺 ai-layering/report-app | 2 | 已修：DESCRIPTION 与 ProjectName 补全 |
| P2-3 | 返工后的全量结果没有命令/版本记录 | 2 | 已修：测试与门禁补 01:12 复核证据、文件哈希 |

## 用户决定与后续任务

- 用户决定：允许合并两条旧规则；先把 harness 小任务做完，再做前端设计稿；审查子代理要额外核对“是否过拟合、模型和程序边界是否合理分工”。
- 后续任务：前端设计稿与 SFE 界面/数据页改动另立任务（待用户确认设计稿后实施）。

## 2026-11-24
- 建立任务文件。
- [阶段] plan-ready | 2026-11-24 00:56 | 守则加两条分工规则与一份细则；已核实篇幅余量、安装同步与三平台目标；黑盒场景需新增，施工第一步先试跑（级别：regular）
- [阶段] plan-ready | 2026-11-24 01:02 | 按用户要求加入审查子代理核对过拟合与模型/程序分工；其余方案不变（级别：regular）
- [阶段] approved | 2026-11-24 01:02 | 用户同意合并两条旧规则、先把 harness 小任务做完后再做前端设计稿，并要求审查子代理额外审过拟合与模型/程序分工（用户原话：“本次你在做这个任务前先把harness项目的这个小任务做完，允许合并两条旧规则，然后加一个点审查子代理也不要审查系统是否过拟合以及模型和程序边界是否合理分工。”）（要同步的文档：先改:core/CONSTITUTION.md；先改:core/rules/ai-system-design.md；先改:skills/review/SKILL.md；实现后:README.md；不用改:platforms/dsh/appendix.md；不用改:platforms/claude/appendix.md；不用改:platforms/codex/appendix.md）（级别：regular）
- [阶段] tests | 2026-11-24 01:03 | 不适用：本任务只改规则文本与审查清单，没有可写的程序测试；用 install.py check、行数统计和条款检索核对
- [阶段] implemented | 2026-11-24 01:04 | 守则合并两条并新增两条（模型/程序分工、不过拟合，指向细则）；新增 37 行细则；审查手册加第 9 条（审查子代理核对过拟合与边界）；README 同步；新增 ai-layering 黑盒场景与提示。install.py check 通过，155 个单测通过。
- 2026-11-24 01:06：第 1 轮独立审查 fail（M1–M4、P1–P8）。按清单返工：角色范围与 scope、fixture 改 unittest、判定统一到方案层、恢复“不过度分类”、补按需读取入口、审查清单去重、允许数据驱动例外、统一场景计数、AC 引文用原文、修正命令路径与记录、每节补例子、把“判断”改为“取舍”并写明业务判断归程序。复核：check 通过，155 个单测通过，fixture 1 个测试通过，守则+分级 170/170 行，细则 41/60 行，审查手册 84/150 行。
- 2026-11-24 01:06：M1 属技术细节（补角色写范围与 scope 记录，不改变范围与验收），按《任务分级与施工流程》记入本文件，不重新批准。
- 2026-11-24 01:12：第 2 轮审查 fail（M5、P2-1/2/3）。修：细则“分工”例子换成退款审核，不再与 ai-layering 场景同源；plan 行数证据统一为 170；setup.ps1 文档补 ai-layering/report-app；progress 补复核证据与哈希。复核：check 通过，155 个单测通过，守则 77+93=170，细则 41 行。
- 2026-11-24 01:23：独立验收（acceptor）安装三平台成功（dsh/claude/codex，安装器自动备份；备份路径与回退哈希见 acceptance.md）。AC-01/02/03/05/06 通过；AC-04 无提示黑盒无法验证/待用户（无 `DEEPSEEK_API_KEY`，子代理开不了图形界面新会话）。验收记录：`acceptance.md`。
- 2026-11-24 01:24：任务 paused，等用户用新的 DSH 图形界面会话跑 `evals/dsh-blackbox/prompts/ai-layering.md` 并交回轨迹；交回后 resume → 独立判定 AC-04 → done。
- 2026-11-24 01:37:32：用户把 api.txt 放到 harness 目录并让自行跑；第一轮黑盒跑通但命令被 Windows ACL 挡住，judge 判 AC-04 不通过（测试清单缺击穿硬编码的用例）。按发现给细则加“样例例外配对照测试”，三平台重装（指纹 e6d114f7…）。
- 2026-11-24 01:40:29：第二轮黑盒（work7k2）方案合规但仍没写“A 不带豁免”的对照；归因为细则在按需读取里、助手没读，于是把要求写进常驻守则“不过拟合”一条；三平台重装（指纹 080622d1…）。
- 2026-11-24 01:46：第三轮黑盒（work9m4）方案含“不传豁免时 A 会被标”的对照，judge2 判 AC-04 通过；reviewer 复查守则句 pass。等待验收更新。
- [阶段] review:fail | 2026-11-24 01:12 | 第 1 轮 fail：M1-M4、P1-P8；已按清单返工，待原审查者复查
- [阶段] implemented | 2026-11-24 01:16 | 第 2 轮返工：细则例子改为退款审核（不与 ai-layering 同源）；plan 行数证据统一 170；setup.ps1 文档补 ai-layering/report-app；progress 补复核证据与哈希。check 通过，155 单测通过。
- [阶段] review:pass | 2026-11-24 01:19 | 第 3 轮复查 pass：必须修 0 条；P2 1 条（progress 证据时间标签）已修为 01:16；AC-04 仍无法验证/待用户，待安装与验收
- [阶段] paused | 2026-11-24 01:24 | 三平台已安装并通过安装产物验收（AC-01/02/03/05/06）；AC-04 无提示黑盒需要新的 DSH 图形界面会话，本机无 API key、子代理开不了新会话；等用户跑 ai-layering 场景并交回轨迹
- [阶段] resume | 2026-11-24 01:36 | 用户提供 api.txt 让自行跑黑盒；首轮判定发现测试清单缺击穿硬编码的用例，补细则后重跑
- [阶段] review:fail | 2026-11-24 01:37 | 黑盒判定 AC-04 未通过：测试清单缺一个能击穿硬编码的用例；按发现补细则并重跑
- [阶段] implemented | 2026-11-24 01:46 | 第三轮返工：守则和细则补对照测试要求；三平台重装；第三轮黑盒判定通过；check 通过 155 单测通过
- [阶段] review:pass | 2026-11-24 01:46 | 第三轮返工复查 pass：守则与细则的对照测试要求清楚通用；AC-04 第三轮黑盒通过
- [阶段] acceptance:pass | 2026-11-24 01:50 | 最终验收通过：AC-01 至 AC-06 全部通过；AC-04 第三轮轨迹 judge2 判通过；三平台最终安装指纹一致
- [阶段] done | 2026-11-24 01:50 | 规则、细则、审查清单已装到 dsh、claude、codex；三轮黑盒后 AC-04 通过；155 单测通过
