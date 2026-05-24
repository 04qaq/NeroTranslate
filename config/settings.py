"""配置定义与持久化模块."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

# 项目根目录 (config/ 的父目录)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _config_dir() -> Path:
    base = os.environ.get("NERO_CONFIG_DIR", "")
    if base:
        return Path(base)
    return Path(os.environ.get("APPDATA", ".")) / "NeroTranslate"


def _config_path() -> Path:
    return _config_dir() / "config.json"


def resolve_path(path: str) -> str:
    """相对路径以项目根目录为基准解析，绝对路径原样返回."""
    p = Path(path)
    if p.is_absolute():
        return str(p)
    return str(_PROJECT_ROOT / p)


DEFAULT_SYSTEM_PROMPT = "你是专业翻译器。只输出翻译结果。不要解释。"


@dataclass
class Settings:
    hotkey: str = "Ctrl+`"
    auto_close_ms: int = 5000
    autostart: bool = False
    translation_enabled: bool = True
    dict_fail_notify: bool = False
    ai_stream: bool = True

    # ── AI 接口配置 (OpenAI 兼容格式) ──
    ai_endpoint: str = "http://127.0.0.1:8080/v1"
    ai_api_key: str = ""
    ai_model: str = "Hy-MT2-1.8B"
    ai_system_prompt: str = DEFAULT_SYSTEM_PROMPT
    ai_temperature: float = 0.3
    ai_max_tokens: int = 2048

    # ── llama.cpp 本地服务器配置 ──
    # 相对路径以项目根目录为基准，绝对路径直接使用
    llama_server_path: str = "llama/llama-server.exe"
    llama_model_path: str = "models/Hy-MT2-1.8B-Q4_K_M.gguf"
    llama_port: int = 8080
    llama_host: str = "127.0.0.1"
    llama_ngl: int = 99
    llama_context_size: int = 4096

    @classmethod
    def load(cls) -> Settings:
        path = _config_path()
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                # 过滤掉不存在的字段，兼容版本升级
                valid = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
                return cls(**valid)
            except (json.JSONDecodeError, TypeError):
                pass
        return cls()

    def save(self) -> None:
        d = _config_dir()
        d.mkdir(parents=True, exist_ok=True)
        _config_path().write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def as_ai_kwargs(self) -> dict[str, Any]:
        """返回 AI 翻译客户端的初始化参数."""
        return {
            "base_url": self.ai_endpoint,
            "api_key": self.ai_api_key,
            "model": self.ai_model,
            "system_prompt": self.ai_system_prompt,
            "temperature": self.ai_temperature,
            "max_tokens": self.ai_max_tokens,
        }
