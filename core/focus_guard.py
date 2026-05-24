"""获取前台窗口句柄."""

from __future__ import annotations

from ctypes import windll


def get_foreground_window() -> int:
    return windll.user32.GetForegroundWindow()
