"""周报生成：把本周客户金额汇总成一段中文说明。"""

SYSTEM_PROMPT = "你是一名销售助理。根据给定的客户金额，用中文写一段简短周报。"


def summarize(rows, complete):
    """rows: [{"customer": str, "amount": float}]；complete(prompt, user) 由调用方注入。"""
    body = "\n".join(f"{r['customer']}：{r['amount']:.0f} 元" for r in rows)
    return complete(SYSTEM_PROMPT, body)
