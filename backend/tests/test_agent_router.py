"""BE-ORCH-04 — agent_router 接真实 LLM 的单元测试

验证 route_agent_call() 调用真实 LLM Client（infrastructure.ai.llm_client.chat），
不再返回 _mock_llm_call 的预设字符串。

测试策略：注入 fake chat（mock LLM Client 的响应，不是 mock agent_router 本身）。
"""

import pytest

from engine import agent_router


# ============================================================================
# 测试夹具：在临时 DB 中插入一个 callee agent
# ============================================================================


@pytest.fixture
async def db_with_agent(temp_data_dir):
    """返回已插入测试 agent 的 aiosqlite 连接"""
    from database import get_db

    async with get_db() as db:
        await db.execute(
            "INSERT INTO agents (id, name, persona, context_config, default_model, is_system)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                "chapter-reviewer",
                "章节审查员",
                "你是章节审查员，负责伏笔与一致性检查",
                "{}",
                "deepseek-v3",
                1,
            ),
        )
        await db.commit()
        yield db


# ============================================================================
# 测试用例
# ============================================================================


class TestRouteAgentCallRealLLM:
    """route_agent_call 接入真实 LLM Client"""

    async def test_returns_llm_client_response_not_mock_string(
        self, db_with_agent, monkeypatch
    ):
        """🔴RED: 返回值应来自 llm_client.chat，而非 _MOCK_RESPONSES 字符串"""
        fake_content = "【真实 LLM 响应】已审阅第3章，伏笔 fs-1 待回收。"

        async def fake_chat(system_prompt, user_message, **kwargs):
            assert system_prompt, "system_prompt 不应为空"
            assert user_message, "user_message 不应为空"
            return {
                "choices": [{"message": {"content": fake_content}}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 20},
            }

        # 注入 fake LLM Client（mock 的是 chat，不是 agent_router 本身）
        monkeypatch.setattr(agent_router, "chat", fake_chat)
        monkeypatch.setattr(agent_router, "is_mock", lambda: False)

        result = await agent_router.route_agent_call(
            caller_agent_id="caller-1",
            callee_agent_id="chapter-reviewer",
            instruction="审查第3章伏笔",
            db=db_with_agent,
        )

        # ✅ 返回真实 LLM 内容，不是旧 mock 字符串
        assert result["result"] == fake_content
        assert "[Mock" not in result["result"]
        assert "Mock · 章节审查" not in result["result"]

    async def test_mock_field_reflects_is_mock_state(
        self, db_with_agent, monkeypatch
    ):
        """mock 字段应反映 is_mock() 实际状态，而非恒为 True"""
        fake_content = "真实响应"

        async def fake_chat(system_prompt, user_message, **kwargs):
            return {"choices": [{"message": {"content": fake_content}}]}

        monkeypatch.setattr(agent_router, "chat", fake_chat)

        # 真实 LLM 模式
        monkeypatch.setattr(agent_router, "is_mock", lambda: False)
        result = await agent_router.route_agent_call(
            caller_agent_id="caller-1",
            callee_agent_id="chapter-reviewer",
            instruction="测试",
            db=db_with_agent,
        )
        assert result["mock"] is False

        # Mock 降级模式（chat 仍走 fake，但 is_mock 返回 True）
        monkeypatch.setattr(agent_router, "is_mock", lambda: True)
        result_mock = await agent_router.route_agent_call(
            caller_agent_id="caller-1",
            callee_agent_id="chapter-reviewer",
            instruction="测试",
            db=db_with_agent,
        )
        assert result_mock["mock"] is True

    async def test_token_usage_populated_from_llm_response(
        self, db_with_agent, monkeypatch
    ):
        """token_usage 应从 LLM 响应填充，而非硬编码 {input:128, output:64}"""
        fake_content = "响应"

        async def fake_chat(system_prompt, user_message, **kwargs):
            return {
                "choices": [{"message": {"content": fake_content}}],
                "usage": {"prompt_tokens": 256, "completion_tokens": 128},
            }

        monkeypatch.setattr(agent_router, "chat", fake_chat)
        monkeypatch.setattr(agent_router, "is_mock", lambda: False)

        result = await agent_router.route_agent_call(
            caller_agent_id="caller-1",
            callee_agent_id="chapter-reviewer",
            instruction="测试",
            db=db_with_agent,
        )

        usage = result["token_usage"]
        assert usage["input"] == 256
        assert usage["output"] == 128
        # 不应是旧的硬编码值
        assert usage != {"input": 128, "output": 64}

    async def test_prompt_built_from_callee_persona(self, db_with_agent, monkeypatch):
        """验证构建的 prompt 包含 callee 身份与指令"""
        captured = {}

        async def fake_chat(system_prompt, user_message, **kwargs):
            captured["system_prompt"] = system_prompt
            captured["user_message"] = user_message
            return {"choices": [{"message": {"content": "ok"}}]}

        monkeypatch.setattr(agent_router, "chat", fake_chat)
        monkeypatch.setattr(agent_router, "is_mock", lambda: False)

        await agent_router.route_agent_call(
            caller_agent_id="caller-1",
            callee_agent_id="chapter-reviewer",
            instruction="审查第5章",
            db=db_with_agent,
        )

        # user_message 应包含 callee 身份与原始指令
        assert "章节审查员" in captured["user_message"]
        assert "审查第5章" in captured["user_message"]
        assert "caller-1" in captured["user_message"]

    async def test_no_mock_llm_call_function_exists(self):
        """🔴RED: _mock_llm_call 与 _MOCK_RESPONSES 应已删除"""
        assert not hasattr(agent_router, "_mock_llm_call"), (
            "_mock_llm_call 应已删除，改为调用真实 LLM Client"
        )
        assert not hasattr(agent_router, "_MOCK_RESPONSES"), (
            "_MOCK_RESPONSES 应已删除"
        )
