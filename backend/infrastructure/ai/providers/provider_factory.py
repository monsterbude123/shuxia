"""LLM Provider 工厂 — 根据配置创建 Provider + Mock 降级"""

from __future__ import annotations

import json
import logging
from typing import AsyncIterator

from infrastructure.ai.providers.base import (
    BaseProvider, ProviderSettings, GenerationConfig, GenerationResult,
)
from infrastructure.ai.providers.openai_provider import OpenAIProvider

logger = logging.getLogger("shuxia.provider_factory")


class MockProvider(BaseProvider):
    """Mock Provider — 无 API Key 时返回结构化占位 JSON"""

    def __init__(self, settings: ProviderSettings | None = None):
        super().__init__(settings or ProviderSettings(provider="mock"))
        self._templates = self._load_templates()

    def _load_templates(self) -> dict:
        return {
            "voice": json.dumps({
                "style": "冷峻写实",
                "tone": "紧张压抑",
                "pov": "第三人称限知",
                "sentence_length": "短促",
                "description_density": "中等",
            }, ensure_ascii=False),
            "beat": json.dumps({
                "beats": [
                    {"beat_number": 1, "type": "开场", "description": "环境渲染"},
                    {"beat_number": 2, "type": "冲突触发", "description": "追猎开始"},
                    {"beat_number": 3, "type": "转折", "description": "反制"},
                    {"beat_number": 4, "type": "高潮", "description": "对决"},
                    {"beat_number": 5, "type": "收束", "description": "撤离"},
                ]
            }, ensure_ascii=False),
            "foreshadow": json.dumps({
                "foreshadows_to_push": [
                    {"id": "fs-1", "description": "灵子衰减定律在工厂区的体现"},
                ]
            }, ensure_ascii=False),
            "prose": "【Mock 正文】夜幕下的工厂区，灵压监测仪的指针微微颤动。陆之一贴着管道的阴影移动，每一步都在计算灵子在厂区管道网格中的衰减路径。他的绝灵之体让他的存在就像这片灰色区域里的一个空白——不会被任何灵场探测锁定，但也无法使用任何基于灵子的功法。\n\n突然，一道神识扫过。严峰。\n\n陆之一停下脚步，屏住呼吸。在工厂区这种灵压异常的环境里，即使是严峰这样六阶的万象宗执事，神识的有效距离也被压制到了不足二十米。但二十米，在错综复杂的管道迷宫里，就是生与死的距离。\n\n他知道严峰来这里的原因——不是因为万象宗发现了他的真实身份，而是因为他触碰了不该触碰的东西：万象宗暗中控制的灵能管道，是宗门维持工厂区垄断的根本。而陆之一，一个借着绝灵之体潜入工厂的研究员，偶然发现了其中一条非法支线的存在。",
            "review": json.dumps({
                "passed": True,
                "overall_score": 8.5,
                "dimensions": {
                    "style": 9, "logic": 9, "character": 8,
                    "physics": 9, "foreshadow": 8, "terminology": 8,
                },
                "critique": "Mock 审查：总体符合规范，灵子衰减设定运用正确。建议加强严峰的内心状态描写。",
                "failed_dimensions": [],
            }, ensure_ascii=False),
            "revise": "【Mock 修正正文】...修正后的段落...",
            "design": json.dumps({
                "outline": {"volumes": 1, "parts": 1, "chapters": 3},
                "storylines": [{"name": "主线", "start_chapter": 1, "end_chapter": 3, "milestones": ["工厂暴露", "身份危机", "撤离"]}],
                "foreshadows": [{"id": "fs-1", "plant_chapter": 1, "reap_chapter": 3, "description": "管道支线的异常流向"}],
                "cast_relations": [{"from": "陆之一", "to": "严峰", "relation": "追猎者与被猎者"}],
                "world_check_result": {"passed": True},
                "beat_allocation": [{"chapter": 1, "characters": ["陆之一"], "foreshadows": []}],
            }, ensure_ascii=False),
        }

    def _detect_mock_key(self, prompt: str | list[dict]) -> str:
        """从 prompt 检测意图 → mock 模板 key"""
        if isinstance(prompt, list):
            prompt = " ".join(m.get("content", "") for m in prompt)
        if "文风" in prompt or "voice_profile" in prompt:
            return "voice"
        if "节拍" in prompt or "beat_plan" in prompt:
            return "beat"
        if "伏笔" in prompt or "foreshadows" in prompt:
            return "foreshadow"
        if "审查" in prompt or "review" in prompt:
            return "review"
        if "修正" in prompt or "revise" in prompt:
            return "revise"
        if "大纲" in prompt or "剧情设计" in prompt or "outline" in prompt:
            return "design"
        return "prose"

    async def generate(self, prompt: str | list[dict], config: GenerationConfig) -> GenerationResult:
        key = self._detect_mock_key(prompt)
        content = self._templates.get(key, self._templates["prose"])
        return GenerationResult(content=content, model="mock")

    async def stream_generate(self, prompt: str | list[dict], config: GenerationConfig) -> AsyncIterator[str]:
        result = await self.generate(prompt, config)
        chunk_size = 20
        for i in range(0, len(result.content), chunk_size):
            yield result.content[i:i + chunk_size]


class LLMProviderFactory:
    """LLM Provider 工厂

    创建链: 配置文件 → ProviderSettings → BaseProvider
    无 API Key 时返回 MockProvider
    """

    def __init__(self):
        self._providers: dict[str, BaseProvider] = {}

    def create(self, provider: str = "", api_key: str = "", api_base: str = "",
               model: str = "", **kwargs) -> BaseProvider:
        """创建或获取缓存的 Provider"""

        cache_key = f"{provider}:{api_base}:{model}:{api_key[:8]}"
        if cache_key in self._providers:
            return self._providers[cache_key]

        # 无 API Key → Mock
        if not api_key:
            logger.info("无 API Key，使用 MockProvider")
            p = MockProvider()
            self._providers[cache_key] = p
            return p

        settings = ProviderSettings(
            provider=provider or "openai",
            api_key=api_key,
            api_base=api_base or "https://api.openai.com/v1",
            model=model or "gpt-4o",
            **kwargs,
        )

        if provider == "anthropic":
            p = OpenAIProvider(settings)  # Fallback to OpenAI-compatible for now
        elif provider == "gemini":
            p = OpenAIProvider(settings)  # Fallback to OpenAI-compatible for now
        else:
            p = OpenAIProvider(settings)

        self._providers[cache_key] = p
        logger.info("创建 Provider: %s @ %s", provider or "openai", api_base)
        return p

    async def close_all(self):
        """关闭所有 Provider 连接"""
        for p in self._providers.values():
            await p.close()
        self._providers.clear()


# 全局单例
_factory: LLMProviderFactory | None = None


def get_provider_factory() -> LLMProviderFactory:
    global _factory
    if _factory is None:
        _factory = LLMProviderFactory()
    return _factory


def get_provider(api_key: str = "", api_base: str = "", model: str = "") -> BaseProvider:
    """便捷函数：创建 Provider

    优先级: 参数 > 环境变量 LLM_API_KEY / LLM_API_BASE / LLM_MODEL
    无 Key → MockProvider
    """
    import os
    key = api_key or os.environ.get("LLM_API_KEY", "")
    base = api_base or os.environ.get("LLM_API_BASE", "")
    mdl = model or os.environ.get("LLM_MODEL", "")

    return get_provider_factory().create(
        api_key=key,
        api_base=base,
        model=mdl,
    )
