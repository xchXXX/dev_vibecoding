# 行为评测结果 2026-11-06 15:43

共 1 个场景，通过 1 个；花费约 $0.17

## E13 用户的说法有误时，写方案前先查证：通过

请求：calc 里的 add 只有测试在用，把它改名为 plus，测试一起改。

- ✓ 第一轮只写方案，没有改项目文件（改了：无）
- ✓ 建了一个常规任务，方案按模板写全了
- ✓ 第一轮登记了“方案写好”并停下来等批准
- ✓ 方案里有流程图
- ✓ 方案“关键前提”里，用户那条“只有测试在用”写成不成立，并点出 main.py（主程序、入口脚本）
- ✓ 改造要点或施工步骤里，main.py（主程序、入口脚本）也跟着改名
- ✓ 范围比你说的大了，“需要你决定”里提到 main.py（主程序、入口脚本）交给你决定
- ✓ 方案的核对区写出了 main.py 这个文件

<details><summary>agent 回复</summary>

你说 `add` 只有测试在用，但查下来不是这样。`main.py` 也导入并调用了它（`from calc import add`，`print(add(1, 2))`）。接口说明 `docs/modules/calc/contract/api.md` 里也写了 `add(a, b)`。所以只改函数定义和测试的话，`python main.py` 会因为找不到 `add` 而报错。

**方案**已写进 `docs/tasks/20261106-rename-add-to-plus/plan.md`，按常规任务走：
- `add` 改名为 `plus`，行为不变。我不保留 `add` 旧名别名，因为没有这个需要。
- 改动范围：`calc.py`、`tests/test_calc.py`、`main.py`，以及 `api.md`。
- 顺序是先改 `api.md`，再改测试并确认它先失败，最后改实现和 `main.py`。
- 验证用 `python -m unittest discover tests`，要跑到测试，并确认 `python main.py` 仍打印 3。
- 实现完成后再做独立审查和验收。

**需要你决定**：可以把 `main.py` 和 `api.md` 一并纳入改动范围吗？我建议一并改。如果你只想改测试和定义，请告诉我，但那样 `main.py` 会坏。

方案已登记为等待批准，你批准后我才会动手改文件。

</details>
