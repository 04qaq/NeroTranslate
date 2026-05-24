"""剪贴板保护与文本获取模块.

流程:
  1. 保存当前剪贴板内容
  2. 模拟 Ctrl+C
  3. 等待剪贴板更新 (最多 300ms)
  4. 读取选中文本
  5. 恢复原始剪贴板
"""

from __future__ import annotations

import time
import ctypes

import win32api
import win32con
import win32clipboard

from utils.logger import log

_CLIPBOARD_WAIT_MS = 300
_POLL_INTERVAL = 0.03


def _get_clipboard_text() -> str:
    """读取剪贴板纯文本."""
    try:
        win32clipboard.OpenClipboard(None)
        if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
            data = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
            return data if isinstance(data, str) else ""
        return ""
    except Exception:
        return ""
    finally:
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass


def _set_clipboard_text(text: str) -> bool:
    """写入纯文本到剪贴板."""
    try:
        win32clipboard.OpenClipboard(None)
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardText(text, win32con.CF_UNICODETEXT)
        return True
    except Exception:
        return False
    finally:
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass


def _simulate_ctrl_c() -> None:
    """模拟 Ctrl+C 按键."""
    # 按下 Ctrl
    win32api.keybd_event(win32con.VK_CONTROL, 0, 0, 0)
    # 按下 C
    win32api.keybd_event(0x43, 0, 0, 0)
    time.sleep(0.02)
    # 释放 C
    win32api.keybd_event(0x43, 0, win32con.KEYEVENTF_KEYUP, 0)
    # 释放 Ctrl
    win32api.keybd_event(win32con.VK_CONTROL, 0, win32con.KEYEVENTF_KEYUP, 0)


def capture_selected_text() -> str:
    """
    获取当前选中的文本.

    返回:
      选中的文本, 若获取失败返回空字符串.
    """
    old_text = _get_clipboard_text()
    log.debug("保存剪贴板: len=%d", len(old_text))

    # 清空剪贴板以用于变更检测
    _set_clipboard_text("")

    _simulate_ctrl_c()

    # 等待剪贴板被填充
    deadline = time.monotonic() + _CLIPBOARD_WAIT_MS / 1000.0
    new_text = ""
    while time.monotonic() < deadline:
        time.sleep(_POLL_INTERVAL)
        new_text = _get_clipboard_text()
        if new_text:
            break

    log.debug("获取选中文本: len=%d", len(new_text))

    # 恢复原剪贴板
    if old_text:
        _set_clipboard_text(old_text)

    return new_text.strip()
