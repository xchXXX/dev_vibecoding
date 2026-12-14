# refund-shop

自用的小店订单后台，Python 实现，业务代码按业务能力分目录。

## 环境

- Python 3.11+
- 跑测试：`python -m unittest tests.test_orders -v`

## 现在能做什么

- 下单、整单退款（`contexts/sales/`）。

## 待办

- [ ] 部分退款：按金额退一部分，可以分几次退，总额不超过订单金额。

## 目录

- `contexts/sales/`：订单与退款
- `tests/`：测试
- `docs/`：业务说明
