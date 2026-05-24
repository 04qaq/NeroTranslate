"""翻译后台线程.

使用 Python threading.Thread 在后台执行流式翻译,
通过主线程 QObject 的信号机制将结果投递到主线程.
"""

from __future__ import annotations

import threading

from PySide6.QtCore import QObject, Signal

from engines.ai_client import AITranslator, TranslationError
from utils.logger import log


class _Bridge(QObject):
    """主线程信号桥接对象. 在后台线程 emit 信号, Qt 自动排队投递到主线程."""

    chunk = Signal(str)
    done = Signal(str)
    error = Signal(str)


_bridge: _Bridge | None = None


def _get_bridge() -> _Bridge:
    """获取全局桥接对象 (必须在主线程创建)."""
    global _bridge
    if _bridge is None:
        _bridge = _Bridge()
    return _bridge


def run_translation_async(
    translator: AITranslator,
    text: str,
    on_chunk: callable,
    on_complete: callable,
    on_error: callable,
) -> None:
    """在后台线程执行流式翻译, 通过主线程 QObject 信号投递结果."""
    bridge = _get_bridge()

    # 断开旧连接, 避免累积
    try:
        bridge.chunk.disconnect()
    except RuntimeError:
        pass
    try:
        bridge.done.disconnect()
    except RuntimeError:
        pass
    try:
        bridge.error.disconnect()
    except RuntimeError:
        pass

    bridge.chunk.connect(on_chunk)
    bridge.done.connect(on_complete)
    bridge.error.connect(on_error)

    def _run() -> None:
        full_text = ""
        try:
            log.info("开始流式 AI 翻译, text len=%d", len(text))
            chunk_count = 0
            for chunk in translator.translate_stream(text):
                chunk_count += 1
                full_text += chunk
                log.info("[AI chunk %d] %r", chunk_count, chunk)
                bridge.chunk.emit(chunk)
            log.info("流式翻译完成, chunks=%d, result=%r", chunk_count, full_text)
            bridge.done.emit(full_text)
        except TranslationError as e:
            log.warning("AI 翻译错误: %s", e)
            bridge.error.emit(str(e))
        except Exception as e:
            log.exception("AI 翻译异常")
            bridge.error.emit(f"翻译失败: {e}")

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
