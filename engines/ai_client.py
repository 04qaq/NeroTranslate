"""AI 翻译客户端 — OpenAI 兼容接口.

本模块为 AI 翻译功能预留接口，遵循 OpenAI Chat Completions API 规范.
接入任意兼容 OpenAI 格式的服务 (Ollama, vLLM, DeepSeek, OpenAI 等) 即可工作.

第一阶段不执行实际 HTTP 调用，仅定义接口和数据结构.
第二阶段接入 httpx 实现真正的请求与流式解析.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from typing import Any

DEFAULT_SYSTEM_PROMPT = "你是专业翻译器。只输出翻译结果。不要解释。"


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
        """返回完整的 /chat/completions URL."""
        base = self.base_url.rstrip("/")
        return f"{base}/chat/completions"


class AITranslator:
    """OpenAI 兼容格式的 AI 翻译客户端.

    使用方式:
        client = AITranslator(AIConfig(
            base_url="http://127.0.0.1:8080/v1",
            model="Hy-MT2-1.8B",
        ))
        # 同步
        result = client.translate("Hello world")
        # 流式
        for chunk in client.translate_stream("Hello world"):
            print(chunk, end="")
    """

    def __init__(self, config: AIConfig | None = None):
        self._config = config or AIConfig()

    @property
    def config(self) -> AIConfig:
        return self._config

    # ── 同步接口 ──

    def translate(self, text: str) -> str:
        """同步翻译，返回完整结果.

        第二阶段实现:
            import httpx
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    self._config.chat_endpoint,
                    headers=self._config.to_headers(),
                    json=self._config.to_request_body(text, stream=False),
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        """
        raise NotImplementedError("AI 翻译将在第二阶段接入")

    # ── 异步接口 ──

    async def translate_async(self, text: str) -> str:
        """异步翻译，返回完整结果.

        第二阶段实现:
            import httpx
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    self._config.chat_endpoint,
                    headers=self._config.to_headers(),
                    json=self._config.to_request_body(text, stream=False),
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        """
        raise NotImplementedError("AI 翻译将在第二阶段接入")

    # ── 流式接口 ──

    def translate_stream(self, text: str) -> Iterator[str]:
        """流式翻译，逐 token 返回.

        第二阶段实现:
            import httpx
            with httpx.Client(timeout=60) as client:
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
                            if data_str == "[DONE]":
                                break
                            import json
                            data = json.loads(data_str)
                            delta = data["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
        """
        raise NotImplementedError("AI 翻译将在第二阶段接入")

    async def translate_stream_async(self, text: str) -> AsyncIterator[str]:
        """异步流式翻译.

        第二阶段实现:
            import httpx
            async with httpx.AsyncClient(timeout=60) as client:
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
                            if data_str == "[DONE]":
                                break
                            import json
                            data = json.loads(data_str)
                            delta = data["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
        """
        raise NotImplementedError("AI 翻译将在第二阶段接入")


# ── 工厂函数 ──

def create_translator(settings) -> AITranslator:
    """从 Settings 对象创建 AI 翻译客户端."""
    return AITranslator(AIConfig(**settings.as_ai_kwargs()))
