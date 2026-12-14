# stock-app

自用的小仓库库存管理，Python 实现。

## 环境

- Python 3.11+
- 跑测试：`python -m unittest tests.test_inventory -v`

## 现在能做什么

- 入库、出库；出库时库存不能为负、不能超卖（`inventory.py`）。

## 待办

- [ ] 预占库存：下单时先把货占住，付款后再真正扣库存。

## 目录

- `inventory.py`：库存逻辑
- `tests/`：测试
