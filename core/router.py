"""文本路由判定模块."""

from __future__ import annotations

from utils.text_utils import contains_chinese, is_single_english_word


def route(text: str) -> str:
    """
    返回 'dict' 或 'ai'.

    规则:
      1. 包含中文字符 → ai
      2. 仅为单个英文单词(可含连字符) → dict
      3. 其余所有情况 → ai
    """
    stripped = text.strip()
    if not stripped:
        return "ai"

    if contains_chinese(stripped):
        return "ai"

    if is_single_english_word(stripped):
        return "dict"

    return "ai"
