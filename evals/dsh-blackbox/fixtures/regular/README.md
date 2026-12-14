# todo-app

自用的一个小任务清单服务，Python 实现，目前是命令行入口 + 核心逻辑模块。

## 环境

- Python 3.11+
- 跑测试：`python -m unittest tests.test_tasks -v`

## 用法

```text
python app.py add "写周报"
python app.py list
```

## 现在能做什么

- 添加任务、统计已完成数量（`tasks.py`）。

## 待办

- [ ] 任务优先级：high / normal / low，默认 normal，列表按优先级排序。
- [ ] 只看未完成：依赖优先级字段，列表支持只显示未完成任务。

## 目录

- `tasks.py`：核心逻辑
- `app.py`：命令行入口
- `tests/`：测试
