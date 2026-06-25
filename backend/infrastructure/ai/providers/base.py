"""LLM Provider 基类 — 统一生成接口"""

from __future__ import annotations

import os
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator

logger = logging.getLogger("shuxia.providers")


# ============================================================================
# DTO
# ============================================================================


@dataclass
class GenerationConfig:
    """生成配置"""
    model: str = ""
    max_tokens: int = 2048
    temperature: float = 0.7
    response_format: dict | None = None  # {"type": "json_object"} or {"type": "json_schema", ...}
    extra_body: dict | None = None


@dataclass
class GenerationResult:
    """生成结果"""
    content: str = ""
    token_usage: dict = field(default_factory=dict)  # {"prompt": N, "completion": N}
    finish_reason: str = "stop"
    model: str = ""


@dataclass
class ProviderSettings:
    """Provider 配置 DTO"""
    provider: str = "openai"  # openai | anthropic | gemini
    api_key: str = ""
    api_base: str = ""
    model: str = ""
    extra_headers: dict | None = None
    timeout: float = 120.0
    max_retries: int = 2


# ============================================================================
# 基类
# ============================================================================


class BaseProvider(ABC):
    """LLM Provider 抽象基类

    使用方式:
        provider = OpenAIProvider(settings)
        result = await provider.generate(prompt, config)
    """

    def __init__(self, settings: ProviderSettings):
        self.settings = settings

    @abstractmethod
    async def generate(self, prompt: str | list[dict], config: GenerationConfig) -> GenerationResult:
        """非流式生成"""
        ...

    @abstractmethod
    async def stream_generate(self, prompt: str | list[dict], config: GenerationConfig) -> AsyncIterator[str]:
        """流式生成，逐 token yield"""
        ...

    async def close(self):
        """关闭连接池"""
        pass
