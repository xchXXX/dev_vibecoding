# 验收记录：改动先同步定义行为的文档，实现后再对账

由独立验收者填写。结论只用：通过 / 不通过 / 无法验证 / 待验 / 待用户。

| 编号 | 结论 | 证据 | 遗留问题 |
|---|---|---|---|
| AC-01 | 通过 | 第 1 轮：缺“要同步的文档”一节被拒（常规、GTO）；写“无”通过；极小任务不写通过。第 2 轮复验：以上结论不变；路径不加反引号被拒并给出写法；模板 `core/templates/plan.md` 第 35 行、`plan-writing.md` 第 7 行已写明“路径用反引号括起来”，第 1 轮的建议已处理 | 无 |
| AC-02 | 通过 | 第 1 轮：“先改”的接口文档没改就登记 tests 被拒并点名；改后通过。第 2 轮复验：基本场景不变；approved 登记里记下了文档清单（`先改:docs/modules/calc/contract/api.md；实现后:README.md`）；批准后把格子改成“以后再说”、改成不带原因的“不用改”、删掉这一行、把“先改”改成“实现后”、换成别的路径、删掉整节，登记 tests 都被拒；改成“不用改：这次不涉及接口”放行；implemented 阶段删掉 README 行同样被拒。第 1 轮的建议已处理 | 无 |
| AC-03 | 通过 | 第 1 轮结论保留；第 2 轮因 task.py 改动顺带复验：“实现后”的 README 没改就登记 implemented 被拒并点名 README.md，改后通过 | 无 |
| AC-04 | 通过 | review 手册“派发”第 2 条交文档、“审查者查什么”第 4 条文档一致；reviewer.md 第 2 条写明固定检查项；acceptor.md 和“验收循环”写明照文档试、不一致算不通过；gto 手册第 16、27、32、33 行写明先改文档、派子代理时交“先改”的文档；levels.md“文档先行”一节为唯一定义，守则、file-layout、plan-writing 都只引用它；README 第 48 行补了用法 | 无 |
| AC-05 | 通过 | 第 2 轮用第 1 轮的复现复验 `evals/run.py` 新检查：情况 A（先用 python 变量写测试、后改文档）、情况 B（批准前 sed 改 plan.md、之后先测试后文档）、情况 C（只改文档没改测试）都返回 False；对照（先文档后测试）返回 True。另外加测 8 种：同一命令先文档后 python 写测试 True、先 python 写测试后文档 False、变量最近一次赋值指向 plan.md 后写入不算、sed 引号表达式改测试、只读命令带 `2>/dev/null`、`Path(...).write_text`、被拦下的编辑不算、文档内容里出现 `> tests/…` 字样，判断都正确（含第 4 轮审查后才改的“赋值记录任何字符串”）。7 份真实 E12 会话离线重判全部 True，其中 11:44、11:46 两份现在确实认出了 python 写测试，新的一份（epuisroc，12:05）我逐条读过：Edit 接口文档（#13）在 Edit 测试（#14）之前。`EvalCheckerTest` 4 个通过。新全量模拟考里 E12 通过 | 建议修：认不出的写法（shell 变量、cp、`open(p, mode='w')` 等）会判不通过，属于从严一侧，检查程序的说明里已写明“不通过时先读会话记录” |
| AC-07 | 通过 | 第 1 轮：用自造会话记录调用 `done_check.problem`：唯一操作是被拦下的 `stage review` → 叫回并提示“下一步：交独立审查”，不报违规（对照：没被拦、没派子代理的登记仍报不合规）；测试输出中间含 `The user doesn't want to proceed`、`This command requires approval`、`harness 拦截` 等，有计数或没计数都算跑过测试；结果开头是这些说法才算被挡下；“Ran 0 tests”仍拦。步骤有“阻塞”时登记 done 显示 `awaiting-user`，全部“完成”时显示 `done`。第 2 轮因 task.py 改动复验：阻塞步骤登记 done 仍是 `awaiting-user`；done_check.py 没再改过 | 无 |
| AC-06 | 通过 | 第 2 轮复验：单元测试 76 个通过；`install.py check` 通过；project-ops 测试 9 个通过。`evidence/evals-full2-E1-E12.md` 和 `.tmp/evals/results-20261106-120544.md` 内容一致，12/12 通过；代码最后一次修改是 11:56:54（`evals/run.py`、`tests/test_harness.py`），E1 从 11:57:02 开始，后面 11 道题依次到 12:04，跑的是最终代码；12 份会话记录都在 | 无 |

### 问题 1（AC-05，必须修；第 2 轮复验已解决）
- 位置：`evals/run.py` 的 `doc_edited_before_tests` 和 `SHELL_WRITE`。
- 问题：①没认出任何改测试的操作时（`test is None`）直接判通过；助手用 python 改测试（`p='tests/test_calc.py'` … `open(p,'w')`），6 次里有 2 次是这种写法，认不出来。②`sed -i` 那一支用 `\S+` 匹配表达式，`sed -i 's#^| docs/modules/calc/contract/api.md |#…#' plan.md` 被当成改了接口文档；6 次里有 3 次批准前这样改过 plan.md。
- 为什么：这两处都会让“先改测试、后改文档”的错误顺序判成通过，E12 就证明不了它要证明的事；最终证据里的“通过”正是靠第①条放行的。
- 复现：在 scratchpad 临时目录造会话记录，调用 `doc_edited_before_tests`。情况 A：先 Bash `python3 - <<'EOF'\np='tests/test_calc.py'\nopen(p,'a').write('x')\nEOF`，再 Edit `…/contract/api.md`，现在返回 True（应为 False）。情况 B：先 Bash `sed -i 's#^| docs/modules/calc/contract/api.md |#…#' docs/tasks/x/plan.md`，再 Edit `tests/test_calc.py`，再 Edit `…/contract/api.md`，现在返回 True（应为 False）。对照：只有两条 Edit、先测试后文档时返回 False。
- 建议：没认出改测试时不判通过（可以退一步看 git，测试文件确实改了却认不出时判“认不出”，不判通过）；python 写文件要认出变量写法，或者干脆按命令里出现路径的先后、配合 git 结果判断；sed 只认最后一个参数，不要在表达式里找路径。修完后用现有 6 份会话记录离线重判（不花钱），再给这两处补单元测试。
- 另记：这个检查程序是在 review:pass（11:30）之后的 11:45 改的，没有重新登记 implemented、也没交审查，所以这次修改没被审查过。

## 轮次
- 第 1 轮（2026-11-06）：AC-01～04、AC-06、AC-07 通过；AC-05 不通过（E12 检查程序放水，助手行为本身达标）。建议修 2 条（路径要用反引号没写进模板；批准后改坏文档表不会被发现）。
- 第 2 轮（2026-11-06）：用第 1 轮的复现复验 AC-05，通过；受影响的 AC-01、AC-02 复验通过，两条建议都已处理；因 task.py、run.py 改动顺带复验 AC-03、AC-06、AC-07（阻塞步骤登记 done 仍显示 `awaiting-user`），都通过；AC-04 未受影响，保留原结论。第 4 轮审查之后才改的那一处（变量赋值记录任何字符串）已核对，判断正确。

## 总体结论
通过：7 个验收点全部通过，没有必须修的问题；只剩 1 条建议修（E12 认不出的写法会判不通过，属于从严）。
