"""小的文本工具。"""


def normalize(text):
    """把多余空白压成一个空格。"""
    return " ".join(text.split())
