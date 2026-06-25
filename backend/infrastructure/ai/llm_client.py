"""最小 LLM Client — OpenAI 兼容接口

支持 DeepSeek / 方舟 / OpenAI 等兼容 API。
无 API Key 时自动降级 Mock（返回结构化占位 JSON）。
"""

from __future__ import annotations

import json
import os
import logging
from typing import Optional

from openai import AsyncOpenAI

logger = logging.getLogger("shuxia.llm")


# ============================================================================
# 配置
# ============================================================================

def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default).strip()


LLM_API_KEY = _env("LLM_API_KEY")
LLM_BASE_URL = _env("LLM_BASE_URL") or None
LLM_MODEL = _env("LLM_MODEL", "deepseek-v4-flash")


def is_mock() -> bool:
    """当前是否处于 Mock 模式（懒检查，允许 .env 在 import 后加载）"""
    key = _env("LLM_API_KEY")
    force = _env("LLM_MOCK", "").lower() in ("1", "true", "yes")
    return not key or force


# ============================================================================
# Client
# ============================================================================

_client: Optional[AsyncOpenAI] = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        api_key = _env("LLM_API_KEY")
        kwargs = {"api_key": api_key or "mock-key"}
        base_url = _env("LLM_BASE_URL")
        if base_url:
            kwargs["base_url"] = base_url
        _client = AsyncOpenAI(**kwargs)
    return _client


# ============================================================================
# Mock 响应
# ============================================================================

_MOCK_RESPONSES = {
    "outline": json.dumps({
        "volumes": [{
            "number": 1, "title": "开篇",
            "parts": [{
                "number": 1, "title": "序幕",
                "chapters": [
                    {"number": 1, "title": "第一章", "synopsis": "主角登场"},
                    {"number": 2, "title": "第二章", "synopsis": "冲突展开"},
                    {"number": 3, "title": "第三章", "synopsis": "转折点"},
                ]
            }]
        }]
    }, ensure_ascii=False),
    "storylines": json.dumps([
        {"name": "主线", "start_chapter": 1, "end_chapter": 3, "milestones": [], "arc_type": "成长"}
    ], ensure_ascii=False),
    "foreshadows": json.dumps([
        {"id": "f1", "description": "伏笔示例", "planted_chapter": 1, "trigger_chapter": None, "resolved_chapter": None}
    ], ensure_ascii=False),
    "cast_relations": json.dumps({"主角": {"relations": []}}, ensure_ascii=False),
    "world_check": json.dumps({"passed": True, "issues": []}, ensure_ascii=False),
    "beat_allocation": json.dumps([{"chapter_number": 1, "scene_sequence": ["开场", "发展", "高潮", "结局"], "characters": ["主角"], "foreshadow_ids": ["f1"], "storyline_milestones": []}], ensure_ascii=False),
    "test": json.dumps({"ok": True}, ensure_ascii=False),
    "doc_gate": json.dumps({"passed": True, "missing_items": []}, ensure_ascii=False),
    "context": json.dumps({
        "t0_hard": [], "t1_triggered": [], "t2_categorical": [], "t3_dynamic": []
    }, ensure_ascii=False),
    "beat_plan": json.dumps({"beats": [{"name": "开场", "description": "场景描写"}]}, ensure_ascii=False),
    "voice_profile": json.dumps({"style": "叙事", "tone": "中性", "pov": "第三人称"}, ensure_ascii=False),
    "draft": "这是一段 Mock 生成的小说正文。在真实 LLM 模式下，这里将是 AI 生成的章节内容。",
    "review": json.dumps({
        "passed": True, "overall_score": 85, "dimensions": {}, "failed_dimensions": [], "critique": "通过"
    }, ensure_ascii=False),
    "arc_suggest": json.dumps({
        "events": [
            {"chapter": 1, "event": "初遇宿敌，埋下心结", "emotional_shift": -30},
            {"chapter": 3, "event": "遭遇重大挫折", "emotional_shift": -50},
            {"chapter": 5, "event": "获得导师指点", "emotional_shift": 20},
            {"chapter": 8, "event": "关键转折事件", "emotional_shift": 40},
            {"chapter": 10, "event": "突破自我，完成蜕变", "emotional_shift": 60},
        ]
    }, ensure_ascii=False),
    "sync": json.dumps({"status": "completed"}, ensure_ascii=False),
}


# ============================================================================
# Chat API
# ============================================================================

async def chat(
    system_prompt: str,
    user_message: str,
    model: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    mock_key: str = "test",
) -> dict:
    """发送聊天请求（Mock 降级或真实 API）

    Returns:
        dict: {"choices": [{"message": {"content": "..."}}]} 格式的响应
    """
    if is_mock():
        fallback = _MOCK_RESPONSES.get(mock_key, "{}")
        try:
            data = json.loads(fallback)
        except json.JSONDecodeError:
            data = fallback
        return {
            "choices": [{"message": {"content": json.dumps(data, ensure_ascii=False) if isinstance(data, dict) else str(data)}}]
        }

    client = _get_client()
    model_name = model or LLM_MODEL
    response = await client.chat.completions.create(
        model=model_name,
        temperature=temperature,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    )
    content = response.choices[0].message.content or ""
    logger.info("LLM chat [%s] -> %d chars", model_name, len(content))
    return {"choices": [{"message": {"content": content}}]}


async def chat_json(
    system_prompt: str,
    user_message: str,
    model: Optional[str] = None,
    mock_key: str = "test",
) -> dict:
    """发送聊天请求，返回解析后的 JSON 对象"""
    result = await chat(system_prompt, user_message, model=model, mock_key=mock_key)
    content = result["choices"][0]["message"]["content"]
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        logger.warning("JSON 解析失败，返回原始字符串")
        return {"raw": content}


async def chat_text(
    system_prompt: str,
    user_message: str,
    model: Optional[str] = None,
    mock_key: str = "draft",
) -> str:
    """发送聊天请求，返回纯文本"""
    result = await chat(system_prompt, user_message, model=model, temperature=0.8, max_tokens=8192, mock_key=mock_key)
    return result["choices"][0]["message"]["content"]
