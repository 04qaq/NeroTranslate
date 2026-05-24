"""翻译结果悬浮弹窗.

特性:
  - 无边框、置顶、不显示在任务栏
  - 不抢占输入焦点
  - 鼠标附近定位，自动屏幕边界修正
  - 5 秒自动关闭，鼠标悬停暂停
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, QPoint, QRect
from PySide6.QtGui import QCursor, QFont, QScreen
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from utils.logger import log as _log
from utils.text_utils import truncate

# ── 样式常量 ──
POPUP_STYLE = """
    QFrame#PopupFrame {
        background-color: #1e1e2e;
        border: 1px solid #45475a;
        border-radius: 8px;
    }
"""

SOURCE_STYLE = """
    QLabel {
        color: #a6adc8;
        font-size: 12px;
        padding: 2px 4px;
    }
"""

RESULT_STYLE = """
    QLabel {
        color: #cdd6f4;
        font-size: 14px;
        padding: 2px 4px;
    }
"""

LOADING_STYLE = """
    QLabel {
        color: #89b4fa;
        font-size: 13px;
        padding: 4px;
    }
"""

STATUS_STYLE = """
    QLabel {
        color: #6c7086;
        font-size: 11px;
        padding: 2px 4px;
    }
"""

POPUP_MIN_WIDTH = 200
POPUP_MAX_WIDTH = 480
CURSOR_OFFSET_X = 20
CURSOR_OFFSET_Y = 20
EDGE_MARGIN = 10


class PopupWindow(QWidget):
    """悬浮翻译结果窗口."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._auto_close_ms = 5000
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._on_auto_close)
        self._is_streaming = False

        self._setup_ui()
        self._setup_window_flags()

    def _setup_window_flags(self) -> None:
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_X11NetWmWindowTypeNotification, True)

    def _setup_ui(self) -> None:
        self.setObjectName("PopupContainer")
        self.setStyleSheet(POPUP_STYLE)

        # 主框架
        self._frame = QFrame(self)
        self._frame.setObjectName("PopupFrame")
        self._frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self._layout = QVBoxLayout(self._frame)
        self._layout.setContentsMargins(12, 10, 12, 10)
        self._layout.setSpacing(4)

        # 原文
        self._source_label = QLabel("")
        self._source_label.setStyleSheet(SOURCE_STYLE)
        self._source_label.setWordWrap(True)
        self._source_label.setMaximumWidth(POPUP_MAX_WIDTH - 24)
        self._source_label.hide()
        self._layout.addWidget(self._source_label)

        # 分隔线
        self._separator = QFrame()
        self._separator.setFrameShape(QFrame.HLine)
        self._separator.setStyleSheet("background-color: #45475a; max-height: 1px;")
        self._separator.hide()
        self._layout.addWidget(self._separator)

        # 翻译结果 / 加载文字
        self._result_label = QLabel("")
        self._result_label.setStyleSheet(RESULT_STYLE)
        self._result_label.setWordWrap(True)
        self._result_label.setMaximumWidth(POPUP_MAX_WIDTH - 24)
        self._layout.addWidget(self._result_label)

        # 状态栏 (引擎标识)
        self._status_label = QLabel("")
        self._status_label.setStyleSheet(STATUS_STYLE)
        self._layout.addWidget(self._status_label)

        # 将 frame 放入主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self._frame)

        self.setMinimumWidth(POPUP_MIN_WIDTH)
        self.setMaximumWidth(POPUP_MAX_WIDTH)

    # ── 公共接口 ──

    def show_loading(self, source_text: str) -> None:
        """显示加载状态 (不启动自动关闭, 等待流式完成)."""
        self._is_streaming = True
        self._source_label.setText(f"原文: {truncate(source_text, 200)}")
        self._source_label.show()
        self._separator.show()
        self._result_label.setText("翻译中…")
        self._result_label.setStyleSheet(LOADING_STYLE)
        self._status_label.setText("AI 翻译中…")
        self._position_near_cursor()
        self.show()

    def show_dict_result(self, source_text: str, result: dict) -> None:
        """显示词典结果."""
        word = result.get("word", source_text)
        phonetic = result.get("phonetic", "")
        definition = result.get("definition", "")

        self._source_label.setText(f"原文: {word}")
        self._source_label.show()
        self._separator.show()

        lines = []
        if phonetic:
            lines.append(f"音标: {phonetic}")
        if definition:
            lines.append(definition)
        self._result_label.setText("\n".join(lines))
        self._result_label.setStyleSheet(RESULT_STYLE)
        self._status_label.setText("本地词典")
        self._position_near_cursor()
        self.show()
        self._start_auto_close()

    def show_ai_result(self, source_text: str, translation: str) -> None:
        """显示 AI 翻译结果."""
        self._source_label.setText(f"原文: {truncate(source_text, 200)}")
        self._source_label.show()
        self._separator.show()
        self._result_label.setText(translation)
        self._result_label.setStyleSheet(RESULT_STYLE)
        self._status_label.setText("AI 翻译")
        self._position_near_cursor()
        self.show()
        self._start_auto_close()

    def append_ai_chunk(self, chunk: str) -> None:
        """流式追加翻译文本."""
        current = self._result_label.text()
        _log.info("[Popup] append_ai_chunk: current=%r, chunk=%r", current, chunk)
        # 首个 chunk 替换掉 "翻译中…" 占位
        if current == "翻译中…":
            self._result_label.setText(chunk)
        else:
            self._result_label.setText(current + chunk)
        self.adjustSize()

    def finish_streaming(self) -> None:
        """流式翻译完成，切换样式并启动自动关闭."""
        self._is_streaming = False
        self._result_label.setStyleSheet(RESULT_STYLE)
        self._status_label.setText("AI 翻译")
        self.adjustSize()
        self._start_auto_close()

    def show_error(self, message: str) -> None:
        """显示错误信息."""
        self._is_streaming = False
        self._source_label.hide()
        self._separator.hide()
        self._result_label.setText(message)
        self._result_label.setStyleSheet("""
            QLabel {
                color: #f38ba8;
                font-size: 13px;
                padding: 4px;
            }
        """)
        self._status_label.setText("错误")
        self._position_near_cursor()
        self.show()
        self._start_auto_close()

    def show_phase1_demo(self, source_text: str, engine: str) -> None:
        """第一阶段演示: 展示获取到的文本和路由结果."""
        self._source_label.setText(f"获取文本: {truncate(source_text, 200)}")
        self._source_label.show()
        self._separator.show()
        self._result_label.setText(f"[第一阶段] 路由到: {engine}\n翻译引擎尚未接入")
        self._result_label.setStyleSheet(RESULT_STYLE)
        self._status_label.setText(f"引擎: {engine}")
        self._position_near_cursor()
        self.show()
        self._start_auto_close()

    def show_no_text(self) -> None:
        """未获取到文本时静默处理 (不弹窗)."""
        pass

    def set_auto_close(self, ms: int) -> None:
        self._auto_close_ms = ms

    # ── 定位 ──

    def _position_near_cursor(self) -> None:
        cursor = QCursor.pos()
        screen = QApplication.screenAt(cursor) or QApplication.primaryScreen()
        if not screen:
            return
        screen_geom: QRect = screen.availableGeometry()

        # 先调整大小以获取正确的尺寸
        self.adjustSize()
        w = self.width()
        h = self.height()

        x = cursor.x() + CURSOR_OFFSET_X
        y = cursor.y() + CURSOR_OFFSET_Y

        # 右边界修正
        if x + w > screen_geom.right() - EDGE_MARGIN:
            x = cursor.x() - w - CURSOR_OFFSET_X
        # 下边界修正
        if y + h > screen_geom.bottom() - EDGE_MARGIN:
            y = cursor.y() - h - CURSOR_OFFSET_Y
        # 左/上边界保底
        x = max(screen_geom.left() + EDGE_MARGIN, x)
        y = max(screen_geom.top() + EDGE_MARGIN, y)

        self.move(x, y)

    # ── 生命周期 ──

    def _start_auto_close(self) -> None:
        self._timer.start(self._auto_close_ms)

    def _on_auto_close(self) -> None:
        self.hide()

    def enterEvent(self, event) -> None:
        """鼠标移入暂停关闭."""
        self._timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        """鼠标移出恢复计时 (流式中不启动)."""
        if not self._is_streaming:
            self._timer.start(self._auto_close_ms)
        super().leaveEvent(event)

    def hideEvent(self, event) -> None:
        self._is_streaming = False
        self._timer.stop()
        super().hideEvent(event)
