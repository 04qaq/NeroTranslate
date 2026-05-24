"""全局快捷键模块.

使用 Windows RegisterHotKey + Qt QAbstractNativeEventFilter 实现.
RegisterHotKey 传 NULL 作为窗口句柄，消息走线程消息队列，由 Qt 事件过滤器捕获.
"""

from __future__ import annotations

import ctypes.wintypes as w

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal
from PySide6.QtWidgets import QApplication

import win32con
import win32gui

from utils.logger import log

WM_HOTKEY = 0x0312

MOD_MAP = {
    "Ctrl": win32con.MOD_CONTROL,
    "Shift": win32con.MOD_SHIFT,
    "Alt": win32con.MOD_ALT,
    "Win": win32con.MOD_WIN,
}

VK_MAP: dict[str, int] = {}
for _ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
    VK_MAP[_ch] = getattr(win32con, f"VK_{_ch}", ord(_ch))
VK_MAP.update({
    "F1": win32con.VK_F1, "F2": win32con.VK_F2, "F3": win32con.VK_F3,
    "F4": win32con.VK_F4, "F5": win32con.VK_F5, "F6": win32con.VK_F6,
    "F7": win32con.VK_F7, "F8": win32con.VK_F8, "F9": win32con.VK_F9,
    "F10": win32con.VK_F10, "F11": win32con.VK_F11, "F12": win32con.VK_F12,
    "`": 0xC0,
})


def parse_hotkey(hotkey_str: str) -> tuple[int, int]:
    parts = [p.strip() for p in hotkey_str.split("+")]
    mods = 0
    key = ""
    for p in parts:
        if p in MOD_MAP:
            mods |= MOD_MAP[p]
        else:
            key = p.upper()
    if not key:
        raise ValueError(f"无法解析快捷键: {hotkey_str}")
    vk = VK_MAP.get(key)
    if vk is None:
        raise ValueError(f"不支持的按键: {key}")
    return mods, vk


class HotkeyManager(QObject):
    """全局热键管理器."""

    triggered = Signal()

    def __init__(self, hotkey_str: str = "Ctrl+`", parent: QObject | None = None):
        super().__init__(parent)
        self._hotkey_str = hotkey_str
        self._mods, self._vk = parse_hotkey(hotkey_str)
        self._id = 1
        self._registered = False

    def register(self) -> bool:
        if self._registered:
            return True
        try:
            win32gui.RegisterHotKey(None, self._id, self._mods, self._vk)
            self._registered = True
            log.info("热键 '%s' 注册成功 (id=%d, mod=%d, vk=%d)",
                     self._hotkey_str, self._id, self._mods, self._vk)
            return True
        except Exception as exc:
            log.warning("热键 '%s' 注册失败 (可能冲突): %s", self._hotkey_str, exc)
            return False

    def unregister(self) -> None:
        if self._registered:
            try:
                win32gui.UnregisterHotKey(None, self._id)
            except Exception:
                pass
            self._registered = False
            log.info("热键 '%s' 已注销", self._hotkey_str)

    @property
    def hotkey_id(self) -> int:
        return self._id

    def hotkey_str(self) -> str:
        return self._hotkey_str

    def is_registered(self) -> bool:
        return self._registered


class HotkeyEventFilter(QAbstractNativeEventFilter):
    """捕获 WM_HOTKEY，分发到对应的 HotkeyManager."""

    def __init__(self, managers: dict[int, HotkeyManager], parent: QObject | None = None):
        super().__init__(parent)
        self._managers = managers

    def nativeEventFilter(self, event_type, message):
        try:
            ptr = message if isinstance(message, int) else int(message)
            msg = w.MSG.from_address(ptr)
        except Exception:
            return False, 0

        if msg.message == WM_HOTKEY:
            mgr = self._managers.get(msg.wParam)
            if mgr is not None:
                log.debug("WM_HOTKEY 捕获: id=%d", msg.wParam)
                try:
                    mgr.triggered.emit()
                except Exception:
                    pass
                return True, 0
        return False, 0


def install_hotkey(app: QApplication, hotkey_str: str = "Ctrl+`") -> tuple[HotkeyManager, HotkeyEventFilter]:
    mgr = HotkeyManager(hotkey_str)
    mgr.register()
    filt = HotkeyEventFilter({mgr.hotkey_id: mgr})
    app.installNativeEventFilter(filt)
    return mgr, filt
