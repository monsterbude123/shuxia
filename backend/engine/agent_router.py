"""Agent Router — Agent 间调用路由

实现 Agent 之间的互调机制：
1. 加载 callee agent 配置
2. 校验 caller 是否有权限调用 callee
3. 构建 prompt 并调用真实 LLM Client（无 API Key 时由 llm_client 自动降级 Mock）
"""

from __future__ import annotations

import json
import logging
import time
from typing import Optional

import aiosqlite

from database import get_db
from infrastructure.ai.llm_client import chat, is_mock

logger = logging.getLogger("shuxia.agent_router")

# ============================================================================
# 常量
# ============================================================================

# Agent 协作配置在 context_config 中的 key
COLLAB_KEY = "agent_collaboration"

# Agent 间调用的系统提示词
_SYSTEM_PROMPT = "你是一个被其他 Agent 调用的协作 Agent。请根据身份与指令输出处理结果。"


# ============================================================================
# 核心路由
# ============================================================================


async def route_agent_call(
    caller_agent_id: str,
    callee_agent_id: str,
    instruction: str,
    db: Optional[aiosqlite.Connection] = None,
) -> dict:
    """Agent 间调用路由。

    Args:
        caller_agent_id: 调用方 Agent ID
        callee_agent_id: 被调用方 Agent ID
        instruction: 调用指令
        db: 可选的外部数据库连接（复用已有连接）

    Returns:
        {
            "caller_agent_id": str,
            "callee_agent_id": str,
            "callee_agent_name": str,
            "instruction": str,
            "result": str,
            "token_usage": {"input": int, "output": int},
            "duration_ms": int,
            "mock": bool,
        }
    """
    t0 = time.perf_counter()

    async def _do_route(db):
        # ── 1. 加载 callee agent ──
        rows = await db.execute_fetchall(
            "SELECT * FROM agents WHERE id = ?", (callee_agent_id,)
        )
        if not rows:
            raise ValueError(f"Agent '{callee_agent_id}' 不存在")

        callee = rows[0]

        # ── 2. 校验权限 ──
        _check_collaboration_permission(caller_agent_id, callee)

        # ── 3. 构建 prompt ──
        user_message = _build_call_prompt(
            callee_name=callee["name"],
            callee_persona=callee["persona"],
            caller_agent_id=caller_agent_id,
            instruction=instruction,
        )

        # ── 4. 调用真实 LLM Client（无 API Key 时 llm_client 内部降级 Mock） ──
        result_text, token_usage = await _call_llm(
            callee_agent_id=callee_agent_id,
            callee_model=callee["default_model"],
            user_message=user_message,
        )

        duration_ms = int((time.perf_counter() - t0) * 1000)

        return {
            "caller_agent_id": caller_agent_id,
            "callee_agent_id": callee_agent_id,
            "callee_agent_name": callee["name"],
            "instruction": instruction,
            "result": result_text,
            "token_usage": token_usage,
            "duration_ms": duration_ms,
            "mock": is_mock(),
        }

    if db is not None:
        return await _do_route(db)
    else:
        async with get_db() as db:
            return await _do_route(db)


# ============================================================================
# 内部工具
# ============================================================================


def _check_collaboration_permission(caller_id: str, callee: aiosqlite.Row) -> None:
    """校验 caller 是否有权限调用 callee。

    策略：
    - 如果 callee 的 context_config 中无 agent_collaboration 配置 → 允许所有调用
    - 如果有 canBeCalledBy 配置且 caller 不在其中 → 拒绝
    """
    try:
        config = json.loads(callee["context_config"]) if isinstance(callee["context_config"], str) else callee["context_config"]
    except (json.JSONDecodeError, TypeError):
        config = {}

    collab = config.get(COLLAB_KEY)
    if not collab:
        return  # 无配置，允许所有

    can_be_called_by = collab.get("canBeCalledBy", [])
    if not can_be_called_by:
        return  # 空列表，允许所有

    if caller_id not in can_be_called_by:
        raise PermissionError(
            f"Agent '{caller_id}' 无权调用 Agent '{callee['id']}'。"
            f"允许的调用方: {can_be_called_by}"
        )


def _build_call_prompt(
    callee_name: str,
    callee_persona: str,
    caller_agent_id: str,
    instruction: str,
) -> str:
    """构建 Agent 间调用的 prompt。"""
    return (
        f"[你被 Agent({caller_agent_id}) 调用]\n\n"
        f"你的身份: {callee_name}\n"
        f"{callee_persona}\n\n"
        f"原始指令:\n{instruction}\n\n"
        f"请根据你的身份和能力，输出处理结果。"
    )


async def _call_llm(
    callee_agent_id: str,
    callee_model: str,
    user_message: str,
) -> tuple[str, dict]:
    """调用真实 LLM Client，返回 (result_text, token_usage)。

    无 API Key 时 llm_client.chat 内部自动降级返回结构化占位响应。
    """
    logger.info(
        "Agent Router LLM call | callee=%s | model=%s | prompt_len=%d",
        callee_agent_id,
        callee_model or "default",
        len(user_message),
    )

    response = await chat(
        system_prompt=_SYSTEM_PROMPT,
        user_message=user_message,
        model=callee_model or None,
        mock_key="default",
    )

    content = response["choices"][0]["message"]["content"]
    usage = response.get("usage") or {}
    token_usage = {
        "input": usage.get("prompt_tokens", 0),
        "output": usage.get("completion_tokens", 0),
    }
    return content, token_usage
