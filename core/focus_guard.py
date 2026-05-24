"""焦点保护模块 —— 确保弹窗不抢占键盘焦点."""

from __future__ import annotations

from ctypes import windll
from ctypes.wintypes import DWORD, HWND


def get_foreground_window() -> int:
    return windll.user32.GetForegroundWindow()


def restore_foreground(hwnd: int) -> None:
    """尝试恢复前台窗口. 仅调用 API, 不做强保证."""
    if hwnd:
        windll.user32.SetForegroundWindow(HWND(hwnd))
