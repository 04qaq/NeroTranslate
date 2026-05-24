"""llama.cpp 本地服务器进程管理.

负责自动启动/停止 llama-server.exe, 通过 HTTP health check 检测就绪.
"""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

from config.settings import Settings, resolve_path
from utils.logger import log


class LlamaServerManager:
    """管理 llama.cpp server 子进程生命周期."""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._process: subprocess.Popen | None = None

    # ── 公共接口 ──

    def start(self) -> bool:
        """启动 llama-server.exe 子进程.

        Returns:
            True 若启动成功或已在运行, False 若配置为空或启动失败.
        """
        server_path = resolve_path(self._settings.llama_server_path)
        model_path = resolve_path(self._settings.llama_model_path)

        if not self._settings.llama_server_path:
            log.info("llama_server_path 为空，跳过自动启动")
            return False

        if not Path(server_path).is_file():
            log.error("llama-server.exe 不存在: %s", server_path)
            return False

        if not Path(model_path).is_file():
            log.error("模型文件不存在: %s", model_path)
            return False

        # 检查端口上是否已有服务在运行
        if self.is_ready():
            log.info("llama-server 已在运行，复用现有服务")
            return True

        cmd = [
            server_path,
            "-m", model_path,
            "--host", self._settings.llama_host,
            "--port", str(self._settings.llama_port),
            "-ngl", str(self._settings.llama_ngl),
            "-c", str(self._settings.llama_context_size),
        ]

        try:
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,  # type: ignore[attr-defined]
            )
            log.info("llama-server 已启动 (pid=%d) on %s:%d",
                     self._process.pid, self._settings.llama_host, self._settings.llama_port)
            return True
        except Exception as exc:
            log.error("启动 llama-server 失败: %s", exc)
            return False

    def stop(self) -> None:
        """终止 llama-server 子进程."""
        if self._process is None:
            return
        if self._process.poll() is not None:
            log.debug("llama-server 已自行退出 (code=%d)", self._process.returncode)
            self._process = None
            return

        log.info("正在停止 llama-server (pid=%d)...", self._process.pid)
        try:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                log.warning("llama-server 未响应 terminate, 强制 kill")
                self._process.kill()
                self._process.wait(timeout=3)
        except Exception as exc:
            log.warning("停止 llama-server 时异常: %s", exc)
        finally:
            self._process = None
            log.info("llama-server 已停止")

    def wait_ready(self, timeout_ms: int = 30000) -> bool:
        """轮询等待服务器就绪.

        Args:
            timeout_ms: 最大等待时间 (毫秒).

        Returns:
            True 若服务器在超时前响应 /v1/models, 否则 False.
        """
        import httpx

        host = self._settings.llama_host
        port = self._settings.llama_port
        url = f"http://{host}:{port}/v1/models"

        deadline = time.monotonic() + timeout_ms / 1000.0
        attempt = 0

        while time.monotonic() < deadline:
            attempt += 1
            try:
                resp = httpx.get(url, timeout=2.0)
                if resp.status_code == 200:
                    log.info("llama-server 就绪 (attempt %d)", attempt)
                    return True
            except Exception:
                pass

            time.sleep(0.5)

        log.warning("llama-server 在 %dms 内未就绪", timeout_ms)
        return False

    def is_ready(self) -> bool:
        """单次检查服务器是否就绪."""
        import httpx

        host = self._settings.llama_host
        port = self._settings.llama_port
        url = f"http://{host}:{port}/v1/models"

        try:
            resp = httpx.get(url, timeout=2.0)
            return resp.status_code == 200
        except Exception:
            return False

    @property
    def is_running(self) -> bool:
        """子进程是否在运行."""
        return self._process is not None and self._process.poll() is None
