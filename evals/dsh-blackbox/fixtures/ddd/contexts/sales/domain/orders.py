"""订单与退款规则。"""


def create_order(order_id, amount):
    """建一笔订单。"""
    if amount <= 0:
        raise ValueError("订单金额必须大于 0")
    return {"id": order_id, "amount": amount, "refunded": 0}


def refund_order(order):
    """整单退款。"""
    if order["refunded"] > 0:
        raise ValueError("订单已经退过款")
    order["refunded"] = order["amount"]
    return order
