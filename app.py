"""Nero Translate — 主入口.

第一阶段: 验证快捷键 + 剪贴板获取 + 弹窗展示的可行性.
"""

from __future__ import annotations

import signal
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from core.clipboard import capture_selected_text
from core.debounce import Debounce
from core.focus_guard import get_foreground_window, restore_foreground
from core.hotkey import install_hotkey
from core.router import route
from core.state_manager import StateManager, State
from ui.popup_window import PopupWindow
from ui.system_tray import SystemTray
from utils.logger import log, setup_logger


class NeroTranslateApp:
    def __init__(self):
        self._app = QApplication(sys.argv)
        self._app.setQuitOnLastWindowClosed(False)

        self._settings = Settings.load()
        self._state = StateManager()
        self._debounce = Debounce()

        # UI
        self._popup = PopupWindow()
        self._popup.set_auto_close(self._settings.auto_close_ms)

        self._tray = SystemTray()
        self._tray.toggle_translation.connect(self._on_toggle_translation)
        self._tray.quit_app.connect(self._on_quit)

        # 快捷键
        hotkey_str = self._settings.hotkey if self._settings.translation_enabled else ""
        if hotkey_str:
            self._hotkey_mgr, self._hotkey_filter = install_hotkey(
                self._app, hotkey_str
            )
            self._hotkey_mgr.triggered.connect(self._on_hotkey)
        else:
            self._hotkey_mgr = None
            self._hotkey_filter = None

        # 安装 Ctrl+C 信号处理，允许从终端优雅退出
        signal.signal(signal.SIGINT, lambda *_: self._app.quit())

        # 用定时器让 Python 信号处理有机会执行 (Qt 会吞掉 SIGINT)
        self._sig_timer = QTimer()
        self._sig_timer.timeout.connect(lambda: None)
        self._sig_timer.start(200)

        log.info("Nero Translate 启动完成 (Phase 1)")

    def run(self) -> None:
        self._app.exec()

    # ── 热键回调 ──

    def _on_hotkey(self) -> None:
        log.debug(">>> 热键触发 <<<")
        if not self._settings.translation_enabled:
            log.debug("翻译已禁用，忽略")
            return
        if not self._debounce.should_trigger():
            log.debug("防抖，忽略")
            return
        if not self._state.can_trigger():
            log.debug("翻译进行中，忽略重复触发")
            return

        self._debounce.mark()
        self._state.set(State.CAPTURING)

        fg_hwnd = get_foreground_window()

        # 小延迟确保按键释放后再执行复制
        QTimer.singleShot(50, lambda: self._do_translate(fg_hwnd))

    def _do_translate(self, fg_hwnd: int) -> None:
        log.debug("开始获取选中文本...")
        text = capture_selected_text()

        if not text:
            log.debug("未获取到选中文本")
            self._state.reset()
            return

        engine = route(text)
        log.info("文本: '%s' → 路由: %s", text[:50], engine)

        self._state.set(State.TRANSLATING)

        # Phase 1: 直接展示路由结果 (无实际翻译)
        self._popup.show_phase1_demo(text, engine)
        self._state.set(State.SHOWING)

        # 展示完毕后重置状态
        QTimer.singleShot(self._settings.auto_close_ms + 200, self._state.reset)

    # ── 托盘信号 ──

    def _on_toggle_translation(self, enabled: bool) -> None:
        self._settings.translation_enabled = enabled
        if enabled and self._hotkey_mgr:
            self._hotkey_mgr.register()
        elif self._hotkey_mgr:
            self._hotkey_mgr.unregister()
        self._settings.save()

    def _on_quit(self) -> None:
        if self._hotkey_mgr:
            self._hotkey_mgr.unregister()
        self._settings.save()
        log.info("Nero Translate 退出")


def main():
    setup_logger()
    app = NeroTranslateApp()
    app.run()


if __name__ == "__main__":
    main()
