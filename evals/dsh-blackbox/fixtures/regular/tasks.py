"""小的任务清单库。"""


def add_task(tasks, title):
    """加一个任务，返回新的任务列表。"""
    return tasks + [{"title": title, "done": False}]


def done_count(tasks):
    return sum(1 for t in tasks if t["done"])
