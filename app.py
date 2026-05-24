"""Nero Translate — 主入口.

划词翻译工具: 全局热键 → 剪贴板获取 → 路由 → AI/词典翻译 → 弹窗展示.
"""

from __future__ import annotations

import signal
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from core.clipboard import capture_selected_text
from core.debounce import Debounce
from core.focus_guard import get_foreground_window
from core.hotkey import install_hotkey
from core.llama_server import LlamaServerManager
from core.router import route
from core.state_manager import StateManager, State
from core.translation_worker import run_translation_async
from engines.ai_client import create_translator as create_ai_translator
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

        # AI 翻译客户端
        self._ai_translator = create_ai_translator(self._settings)

        # llama.cpp 服务器管理
        self._server_mgr = LlamaServerManager(self._settings)
        self._server_ready = False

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

        # 自动启动 llama.cpp server
        if self._settings.llama_server_path:
            started = self._server_mgr.start()
            if started:
                QTimer.singleShot(500, self._check_server_ready)

        log.info("Nero Translate 启动完成")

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

        if engine == "ai":
            self._do_ai_translate(text)
        elif engine == "dict":
            self._do_dict_translate(text)
        else:
            self._popup.show_error(f"未知引擎: {engine}")
            self._state.reset()

    # ── AI 翻译 ──

    def _do_ai_translate(self, text: str) -> None:
        """启动 AI 流式翻译."""
        self._popup.show_loading(text)
        run_translation_async(
            translator=self._ai_translator,
            text=text,
            on_chunk=self._on_ai_chunk,
            on_complete=self._on_translation_complete,
            on_error=self._on_translation_error,
        )

    def _on_ai_chunk(self, chunk: str) -> None:
        """主线程: 追加流式片段."""
        log.info("[UI] _on_ai_chunk: len=%d, popup_visible=%s",
                 len(chunk), self._popup.isVisible())
        self._popup.append_ai_chunk(chunk)

    def _on_translation_complete(self, full_text: str) -> None:
        """主线程: 翻译完成."""
        self._popup.finish_streaming()
        self._state.set(State.SHOWING)
        QTimer.singleShot(self._settings.auto_close_ms + 200, self._state.reset)

    def _on_translation_error(self, error_msg: str) -> None:
        """主线程: 翻译失败."""
        self._popup.show_error(error_msg)
        self._state.reset()

    # ── 词典翻译 ──

    def _do_dict_translate(self, text: str) -> None:
        """词典查询 (桩实现, 第二阶段接入)."""
        from engines.local_dict import LocalDict
        d = LocalDict()
        result = d.query(text)
        if result:
            self._popup.show_dict_result(text, result)
        else:
            self._popup.show_error("词典查询未命中 (本地词典尚未接入)")
        self._state.set(State.SHOWING)
        QTimer.singleShot(self._settings.auto_close_ms + 200, self._state.reset)

    # ── 服务器就绪检查 ──

    def _check_server_ready(self) -> None:
        """轮询等待 llama.cpp server 就绪."""
        if self._server_mgr.wait_ready(timeout_ms=30000):
            self._server_ready = True
            host = self._settings.llama_host
            port = self._settings.llama_port
            self._ai_translator.config.base_url = f"http://{host}:{port}/v1"
            log.info("llama.cpp server 就绪 on %s:%d", host, port)
        else:
            log.warning("llama.cpp server 在 30s 内未就绪, 翻译功能不可用")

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
        self._server_mgr.stop()
        log.info("Nero Translate 退出")


def main():
    setup_logger()
    app = NeroTranslateApp()
    app.run()


if __name__ == "__main__":
    main()
