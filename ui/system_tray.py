"""系统托盘模块."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from utils.logger import log


def _tray_icon() -> QIcon:
    """返回托盘图标.

    先尝试用系统内置图标, 后续可替换为自定义图标.
    """
    # Qt 内置的标准图标
    style = QApplication.style()
    if style:
        pixmap = style.standardPixmap(style.StandardPixmap.SP_FileDialogInfoView)
        if not pixmap.isNull():
            return QIcon(pixmap)
    # 回退: 用 emoji 绘制简单图标 (跨平台可用)
    return QIcon()


class SystemTray(QSystemTrayIcon):
    """系统托盘.

    信号:
      toggle_translation(bool) — 启用/禁用翻译
      open_settings — 打开设置
      quit_app — 退出程序
    """

    toggle_translation = Signal(bool)
    open_settings = Signal()
    quit_app = Signal()

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._translation_enabled = True

        self.setIcon(_tray_icon())
        self.setToolTip("Nero Translate")

        self._menu = QMenu()
        self._menu.setAttribute(Qt.WA_DeleteOnClose)

        self._toggle_action = QAction("暂停翻译")
        self._toggle_action.triggered.connect(self._on_toggle)
        self._menu.addAction(self._toggle_action)

        self._close_action = QAction("关闭软件")
        self._close_action.triggered.connect(self._on_quit)
        self._menu.addAction(self._close_action)

        self._menu.addSeparator()

        self._settings_action = QAction("设置")
        self._settings_action.triggered.connect(lambda: self.open_settings.emit())
        self._menu.addAction(self._settings_action)

        self._menu.addSeparator()

        self._quit_action = QAction("退出")
        self._quit_action.triggered.connect(self._on_quit)
        self._menu.addAction(self._quit_action)

        self.setContextMenu(self._menu)
        self.show()

        log.info("系统托盘已创建")

    def _on_toggle(self) -> None:
        self._translation_enabled = not self._translation_enabled
        if self._translation_enabled:
            self._toggle_action.setText("暂停翻译")
        else:
            self._toggle_action.setText("启用翻译")
        self.toggle_translation.emit(self._translation_enabled)
        log.info("翻译状态: %s", "启用" if self._translation_enabled else "暂停")

    def _on_quit(self) -> None:
        log.info("用户选择退出")
        self.quit_app.emit()
        QApplication.instance().quit()
