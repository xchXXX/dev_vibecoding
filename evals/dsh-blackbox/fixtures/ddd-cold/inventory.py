"""库存记录。"""


def new_record(sku, on_hand=0):
    """建一条库存记录。"""
    if on_hand < 0:
        raise ValueError("库存不能为负")
    return {"sku": sku, "on_hand": on_hand}


def add_stock(record, qty):
    """入库。"""
    if qty <= 0:
        raise ValueError("入库数量必须大于 0")
    record["on_hand"] += qty
    return record


def take_stock(record, qty):
    """出库；不能超卖。"""
    if qty <= 0:
        raise ValueError("出库数量必须大于 0")
    if record["on_hand"] < qty:
        raise ValueError("库存不足")
    record["on_hand"] -= qty
    return record
