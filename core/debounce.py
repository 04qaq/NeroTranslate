"""防重复触发模块."""

from __future__ import annotations

import time


class Debounce:
    def __init__(self, cooldown_ms: int = 800) -> None:
        self._cooldown = cooldown_ms / 1000.0
        self._last_trigger = 0.0

    def should_trigger(self) -> bool:
        now = time.monotonic()
        if now - self._last_trigger >= self._cooldown:
            return True
        return False

    def mark(self) -> None:
        self._last_trigger = time.monotonic()
