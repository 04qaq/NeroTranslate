"""语言检测工具（简易版，必要时可替换为 langdetect 等库）."""

from __future__ import annotations

from utils.text_utils import contains_chinese


def detect(text: str) -> str:
    """返回 'zh' / 'en' / 'mixed' / 'other'."""
    if contains_chinese(text):
        return "zh"
    # 纯 ASCII 可打印字符
    if all(ord(c) < 128 for c in text if c.isalpha()):
        return "en"
    return "other"
