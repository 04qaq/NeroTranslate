"""本地词典翻译模块 (ECDICT-SQLITE).

第一阶段为桩实现，第二阶段接入真实数据库.
"""

from __future__ import annotations

from utils.logger import log


class LocalDict:
    """本地词典查询器."""

    def __init__(self, db_path: str = ""):
        self._db_path = db_path

    def query(self, word: str) -> dict | None:
        """查询单词.

        返回:
            若命中: {"word": str, "phonetic": str, "pos": str, "definition": str}
            若未命中: None
        """
        # 第二阶段实现:
        #   import sqlite3
        #   conn = sqlite3.connect(self._db_path)
        #   ...
        log.debug("词典查询(桩): '%s'", word)
        return None

    def is_available(self) -> bool:
        return False  # 第二阶段完成后改为实际检测
