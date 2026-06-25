"""OpenAI 兼容 Provider — 覆盖 OpenAI / DeepSeek / Ark (豆包) / 智谱GLM 等"""

from __future__ import annotations

import json
import logging
from typing import AsyncIterator

import httpx

from .base import BaseProvider, ProviderSettings, GenerationConfig, GenerationResult

logger = logging.getLogger("shuxia.openai_provider")


class OpenAIProvider(BaseProvider):
    """OpenAI 兼容协议 Provider

    支持所有 OpenAI Chat Completions API 兼容网关:
    - OpenAI (api.openai.com)
    - DeepSeek (api.deepseek.com)
    - 豆包/Ark (ark.cn-beijing.volces.com)
    - 智谱GLM (open.bigmodel.cn)
    - 及其他自定义端点
    """

    def __init__(self, settings: ProviderSettings):
        super().__init__(settings)
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.settings.timeout),
                headers={
                    "Authorization": f"Bearer {self.settings.api_key}",
                    "Content-Type": "application/json",
                    **(self.settings.extra_headers or {}),
                },
            )
        return self._client

    async def generate(self, prompt: str | list[dict], config: GenerationConfig) -> GenerationResult:
        """非流式生成"""
        messages = self._to_messages(prompt)
        body = self._build_body(messages, config, stream=False)

        url = f"{self.settings.api_base}/chat/completions"
        logger.debug("POST %s model=%s", url, config.model or self.settings.model)

        for attempt in range(self.settings.max_retries + 1):
            try:
                resp = await self.client.post(url, json=body)
                resp.raise_for_status()
                data = resp.json()
                choice = data["choices"][0]
                content = choice.get("message", {}).get("content", "")
                if content is None:
                    content = ""
                elif isinstance(content, list):
                    content = "".join(
                        p.get("text", "") if isinstance(p, dict) else str(p) for p in content
                    )
                usage = data.get("usage", {})
                return GenerationResult(
                    content=content,
                    token_usage={"prompt": usage.get("prompt_tokens", 0), "completion": usage.get("completion_tokens", 0)},
                    finish_reason=choice.get("finish_reason", "stop"),
                    model=data.get("model", ""),
                )
            except Exception as e:
                logger.warning("OpenAI generation attempt %d failed: %s", attempt + 1, e)
                if attempt == self.settings.max_retries:
                    raise

        return GenerationResult()  # unreachable

    async def stream_generate(self, prompt: str | list[dict], config: GenerationConfig) -> AsyncIterator[str]:
        """流式生成"""
        messages = self._to_messages(prompt)
        body = self._build_body(messages, config, stream=True)

        url = f"{self.settings.api_base}/chat/completions"
        logger.debug("POST %s (stream) model=%s", url, config.model or self.settings.model)

        async with self.client.stream("POST", url, json=body) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    # ── helpers ──

    def _to_messages(self, prompt: str | list[dict]) -> list[dict]:
        if isinstance(prompt, str):
            return [{"role": "user", "content": prompt}]
        return prompt

    def _build_body(self, messages: list[dict], config: GenerationConfig, stream: bool) -> dict:
        body: dict = {
            "model": config.model or self.settings.model,
            "messages": messages,
            "max_tokens": config.max_tokens,
            "temperature": config.temperature,
            "stream": stream,
        }
        if config.response_format:
            body["response_format"] = config.response_format
        if config.extra_body:
            body.update(config.extra_body)
        return body
