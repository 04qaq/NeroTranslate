"""AI 翻译客户端 — llama.cpp OpenAI 兼容接口.

通过 httpx 调用 llama.cpp server 的 /chat/completions 端点,
支持同步、异步和流式翻译.
"""

from __future__ import annotations

import json as _json
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from typing import Any

import httpx

from utils.logger import log

DEFAULT_SYSTEM_PROMPT = "你是专业翻译器。只输出翻译结果。不要解释。"


class TranslationError(Exception):
    """AI 翻译失败时抛出."""


@dataclass
class AIConfig:
    """AI 翻译客户端配置."""

    base_url: str = "http://127.0.0.1:8080/v1"
    api_key: str = ""
    model: str = "Hy-MT2-1.8B"
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    temperature: float = 0.3
    max_tokens: int = 2048

    def to_headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def to_request_body(self, text: str, stream: bool = False) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": f"将以下内容翻译为中文:\n{text}"},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": stream,
        }

    @property
    def chat_endpoint(self) -> str:
        base = self.base_url.rstrip("/")
        return f"{base}/chat/completions"


class AITranslator:
    """OpenAI 兼容格式的 AI 翻译客户端.

    使用方式:
        client = AITranslator(AIConfig(
            base_url="http://127.0.0.1:8080/v1",
            model="Hy-MT2-1.8B",
        ))
        result = client.translate("Hello world")
        for chunk in client.translate_stream("Hello world"):
            print(chunk, end="")
    """

    def __init__(self, config: AIConfig | None = None):
        self._config = config or AIConfig()

    @property
    def config(self) -> AIConfig:
        return self._config

    # ── 同步 ──

    def translate(self, text: str) -> str:
        """同步翻译，返回完整结果."""
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(
                    self._config.chat_endpoint,
                    headers=self._config.to_headers(),
                    json=self._config.to_request_body(text, stream=False),
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except httpx.ConnectError as e:
            raise TranslationError(f"无法连接 AI 服务器: {e}") from e
        except httpx.ConnectTimeout as e:
            raise TranslationError("连接 AI 服务器超时") from e
        except httpx.HTTPStatusError as e:
            raise TranslationError(f"AI 服务器返回错误 {e.response.status_code}") from e
        except KeyError as e:
            raise TranslationError(f"AI 响应格式异常: {e}") from e

    # ── 异步 ──

    async def translate_async(self, text: str) -> str:
        """异步翻译，返回完整结果."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    self._config.chat_endpoint,
                    headers=self._config.to_headers(),
                    json=self._config.to_request_body(text, stream=False),
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except httpx.ConnectError as e:
            raise TranslationError(f"无法连接 AI 服务器: {e}") from e
        except httpx.ConnectTimeout as e:
            raise TranslationError("连接 AI 服务器超时") from e
        except httpx.HTTPStatusError as e:
            raise TranslationError(f"AI 服务器返回错误 {e.response.status_code}") from e
        except KeyError as e:
            raise TranslationError(f"AI 响应格式异常: {e}") from e

    # ── 流式 ──

    def translate_stream(self, text: str) -> Iterator[str]:
        """流式翻译，逐 token 返回."""
        try:
            with httpx.Client(timeout=60.0) as client:
                with client.stream(
                    "POST",
                    self._config.chat_endpoint,
                    headers=self._config.to_headers(),
                    json=self._config.to_request_body(text, stream=True),
                ) as resp:
                    resp.raise_for_status()
                    for line in resp.iter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str.strip() == "[DONE]":
                                break
                            try:
                                data = _json.loads(data_str)
                                delta = data["choices"][0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except (_json.JSONDecodeError, KeyError, IndexError):
                                continue
        except httpx.ConnectError as e:
            raise TranslationError(f"无法连接 AI 服务器: {e}") from e
        except httpx.ConnectTimeout as e:
            raise TranslationError("连接 AI 服务器超时") from e
        except httpx.HTTPStatusError as e:
            raise TranslationError(f"AI 服务器返回错误 {e.response.status_code}") from e

    async def translate_stream_async(self, text: str) -> AsyncIterator[str]:
        """异步流式翻译."""
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                async with client.stream(
                    "POST",
                    self._config.chat_endpoint,
                    headers=self._config.to_headers(),
                    json=self._config.to_request_body(text, stream=True),
                ) as resp:
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str.strip() == "[DONE]":
                                break
                            try:
                                data = _json.loads(data_str)
                                delta = data["choices"][0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except (_json.JSONDecodeError, KeyError, IndexError):
                                continue
        except httpx.ConnectError as e:
            raise TranslationError(f"无法连接 AI 服务器: {e}") from e
        except httpx.ConnectTimeout as e:
            raise TranslationError("连接 AI 服务器超时") from e
        except httpx.HTTPStatusError as e:
            raise TranslationError(f"AI 服务器返回错误 {e.response.status_code}") from e


# ── 工厂函数 ──

def create_translator(settings) -> AITranslator:
    """从 Settings 对象创建 AI 翻译客户端."""
    return AITranslator(AIConfig(**settings.as_ai_kwargs()))
