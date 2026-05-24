"""文本处理工具."""

from __future__ import annotations

import re

# 中文字符 Unicode 范围
_CHINESE_PATTERN = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")

# 单个英文单词（支持连字符形式如 high-level）
_SINGLE_WORD_PATTERN = re.compile(r"^[a-zA-Z]+(-[a-zA-Z]+)*$")


def contains_chinese(text: str) -> bool:
    return bool(_CHINESE_PATTERN.search(text))


def is_single_english_word(text: str) -> bool:
    return bool(_SINGLE_WORD_PATTERN.match(text.strip()))


def clean_text(text: str) -> str:
    """去除首尾空白，保留内部空白."""
    return text.strip()


def truncate(text: str, max_len: int = 200) -> str:
    """截断文本，超长则加省略号."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "…"
