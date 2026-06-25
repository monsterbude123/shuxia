"""Provider 工厂 + MockProvider + OpenAIProvider 单元测试"""

import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from infrastructure.ai.providers.base import (
    BaseProvider, ProviderSettings, GenerationConfig, GenerationResult,
)
from infrastructure.ai.providers.provider_factory import (
    MockProvider, LLMProviderFactory, get_provider_factory, get_provider,
)
from infrastructure.ai.providers.openai_provider import OpenAIProvider


class TestProviderSettings:
    """ProviderSettings DTO"""

    def test_defaults(self):
        s = ProviderSettings()
        assert s.provider == "openai"
        assert s.api_key == ""
        assert s.timeout == 120.0
        assert s.max_retries == 2

    def test_custom(self):
        s = ProviderSettings(
            provider="gemini",
            api_key="test-key",
            model="gemini-2.0-flash",
        )
        assert s.provider == "gemini"
        assert s.model == "gemini-2.0-flash"


class TestGenerationConfig:
    """GenerationConfig DTO"""

    def test_defaults(self):
        c = GenerationConfig()
        assert c.max_tokens == 2048
        assert c.temperature == 0.7
        assert c.response_format is None

    def test_json_schema(self):
        c = GenerationConfig(
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        assert c.response_format["type"] == "json_object"
        assert c.temperature == 0.3


class TestGenerationResult:
    """GenerationResult DTO"""

    def test_defaults(self):
        r = GenerationResult()
        assert r.content == ""
        assert r.finish_reason == "stop"

    def test_with_content(self):
        r = GenerationResult(content="Hello", model="gpt-4")
        assert r.content == "Hello"
        assert r.model == "gpt-4"


# ============================================================================
# MockProvider
# ============================================================================


class TestMockProvider:
    """MockProvider 功能测试"""

    @pytest.fixture
    def mock(self):
        return MockProvider()

    async def test_generate_voice_intent(self, mock):
        result = await mock.generate("请分析本章文风基准", GenerationConfig())
        assert result.content
        data = json.loads(result.content)
        assert "style" in data

    async def test_generate_beat_intent(self, mock):
        result = await mock.generate("请输出本章节拍计划", GenerationConfig())
        data = json.loads(result.content)
        assert "beats" in data
        assert len(data["beats"]) >= 3

    async def test_generate_review_intent(self, mock):
        result = await mock.generate("请审查章稿", GenerationConfig())
        data = json.loads(result.content)
        assert "passed" in data
        assert "overall_score" in data

    async def test_generate_prose_intent(self, mock):
        result = await mock.generate("请写作本章正文", GenerationConfig())
        assert "Mock 正文" in result.content or len(result.content) > 0

    async def test_generate_with_message_list(self, mock):
        result = await mock.generate(
            [{"role": "user", "content": "请设计大纲"}],
            GenerationConfig(),
        )
        data = json.loads(result.content)
        assert "outline" in data

    async def test_stream_generate(self, mock):
        chunks = []
        async for chunk in mock.stream_generate("写作", GenerationConfig()):
            chunks.append(chunk)
        assert len(chunks) > 0
        combined = "".join(chunks)
        assert len(combined) > 0

    async def test_close(self, mock):
        await mock.close()  # noop, should not raise


# ============================================================================
# LLMProviderFactory
# ============================================================================


class TestLLMProviderFactory:
    """Provider 工厂测试"""

    @pytest.fixture
    def factory(self):
        return LLMProviderFactory()

    def test_create_without_key_returns_mock(self, factory):
        provider = factory.create(api_key="")
        assert isinstance(provider, MockProvider)

    def test_create_with_key_returns_openai(self, factory):
        provider = factory.create(
            api_key="sk-test",
            api_base="https://api.openai.com/v1",
            model="gpt-4",
        )
        assert isinstance(provider, OpenAIProvider)
        assert provider.settings.api_key == "sk-test"
        assert provider.settings.model == "gpt-4"

    def test_create_anthropic_fallback(self, factory):
        """Anthropic/Gemini fallback to OpenAIProvider for now"""
        provider = factory.create(
            provider="anthropic",
            api_key="sk-test",
        )
        assert isinstance(provider, OpenAIProvider)

    def test_cache_reuse(self, factory):
        """Same params returns cached provider"""
        p1 = factory.create(api_key="sk-test", api_base="https://x.com/v1")
        p2 = factory.create(api_key="sk-test", api_base="https://x.com/v1")
        assert p1 is p2

    @pytest.mark.asyncio
    async def test_close_all(self, factory):
        factory.create(api_key="sk-test", api_base="https://x.com/v1")
        factory.create(api_key="sk-test2", api_base="https://y.com/v1")
        await factory.close_all()

    def test_get_provider_env_fallback(self, monkeypatch):
        """get_provider with env vars"""
        monkeypatch.setenv("LLM_API_KEY", "")
        provider = get_provider()
        assert isinstance(provider, MockProvider)

    def test_get_provider_with_key(self):
        provider = get_provider(api_key="sk-test")
        assert isinstance(provider, OpenAIProvider)


# ============================================================================
# OpenAIProvider
# ============================================================================


class TestOpenAIProvider:
    """OpenAIProvider 单元测试（Mock HTTP）"""

    def test_build_body(self):
        p = OpenAIProvider(ProviderSettings(
            api_key="sk-test",
            api_base="https://api.openai.com/v1",
            model="gpt-4",
        ))
        body = p._build_body(
            [{"role": "user", "content": "hi"}],
            GenerationConfig(temperature=0.5, max_tokens=100),
            stream=False,
        )
        assert body["model"] == "gpt-4"
        assert body["temperature"] == 0.5
        assert body["max_tokens"] == 100
        assert body["stream"] is False

    def test_to_messages_str(self):
        p = OpenAIProvider(ProviderSettings())
        msgs = p._to_messages("hello")
        assert msgs == [{"role": "user", "content": "hello"}]

    def test_to_messages_list(self):
        p = OpenAIProvider(ProviderSettings())
        msgs = p._to_messages([{"role": "system", "content": "sys"}])
        assert msgs == [{"role": "system", "content": "sys"}]

    def test_build_body_stream(self):
        p = OpenAIProvider(ProviderSettings(model="gpt-4"))
        body = p._build_body(
            [{"role": "user", "content": "hi"}],
            GenerationConfig(),
            stream=True,
        )
        assert body["stream"] is True

    def test_build_body_with_response_format(self):
        p = OpenAIProvider(ProviderSettings(model="gpt-4"))
        body = p._build_body(
            [{"role": "user", "content": "hi"}],
            GenerationConfig(response_format={"type": "json_object"}),
            stream=False,
        )
        assert body["response_format"] == {"type": "json_object"}


# ============================================================================
# BaseProvider
# ============================================================================


class TestBaseProviderAbstract:
    """BaseProvider 抽象方法"""

    def test_cannot_instantiate_directly(self):
        with pytest.raises(TypeError):
            BaseProvider(ProviderSettings())  # type: ignore

    def test_concrete_inherits(self):
        class TestProv(BaseProvider):
            async def generate(self, prompt, config):
                return GenerationResult(content="test")
            async def stream_generate(self, prompt, config):
                yield "test"

        p = TestProv(ProviderSettings(api_key="k"))
        assert isinstance(p, BaseProvider)
        # close is noop by default
        import asyncio
        asyncio.run(p.close())
