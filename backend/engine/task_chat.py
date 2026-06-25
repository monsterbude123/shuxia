"""Task Chat 核心服务 — Agent/Skill 调用与 SSE 流式输出

处理 Chat 模式和 Builder 模式共用的核心逻辑：
- 从 agents 表加载 Agent 配置
- 从 skills 表加载 Skill 模板
- 构建系统/用户 prompt
- 调用 LLM 流式生成
- 产出 SSE 事件并持久化到 task_history
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

import aiosqlite
from database import get_db
from infrastructure.ai.llm_client import _get_client, LLM_MODEL, is_mock

logger = logging.getLogger("shuxia.task_chat")

# ============================================================================
# SSE 事件发射辅助
# ============================================================================


def _event(event_type: str, **kwargs: Any) -> str:
    """构造单条 SSE 事件行"""
    payload = {"event": event_type, **kwargs}
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ============================================================================
# Prompt 构建
# ============================================================================


async def _load_agent(agent_id: str, db: aiosqlite.Connection) -> dict | None:
    rows = await db.execute_fetchall(
        "SELECT * FROM agents WHERE id = ?", (agent_id,)
    )
    if not rows:
        return None
    return dict(rows[0])


async def _load_skill(skill_id: str, db: aiosqlite.Connection) -> dict | None:
    rows = await db.execute_fetchall(
        "SELECT * FROM skills WHERE id = ?", (skill_id,)
    )
    if not rows:
        return None
    return dict(rows[0])


async def _load_novel_context(
    novel_id: str, chapter_num: int | None, db: aiosqlite.Connection
) -> str:
    """构建 Novel 上下文文本片段，注入到用户消息中"""
    rows = await db.execute_fetchall(
        "SELECT title, taboos, style_convention, world_info, characters "
        "FROM novels WHERE id = ?",
        (novel_id,),
    )
    if not rows:
        return ""

    novel = dict(rows[0])
    parts: list[str] = []

    parts.append(f"# 小说: {novel.get('title', '')}")

    try:
        taboos = json.loads(novel.get("taboos", "[]") or "[]")
        if taboos:
            taboo_lines = [f"- {t if isinstance(t, str) else t.get('statement', str(t))}" for t in taboos[:10]]
            parts.append("## 约束规则\n" + "\n".join(taboo_lines))
    except (json.JSONDecodeError, TypeError):
        pass

    try:
        style = json.loads(novel.get("style_convention", "{}") or "{}")
        if style:
            parts.append(f"## 文风约定\n{json.dumps(style, ensure_ascii=False, indent=2)}")
    except (json.JSONDecodeError, TypeError):
        pass

    try:
        chars = json.loads(novel.get("characters", "[]") or "[]")
        if chars:
            char_summaries = []
            for c in chars[:20]:
                if isinstance(c, dict):
                    char_summaries.append(f"- {c.get('name', '?')}: {c.get('description', '')[:80]}")
            if char_summaries:
                parts.append("## 角色\n" + "\n".join(char_summaries))
    except (json.JSONDecodeError, TypeError):
        pass

    if chapter_num is not None:
        ch_rows = await db.execute_fetchall(
            "SELECT title, scene_description, characters_in_scene, plan_data "
            "FROM chapters WHERE novel_id = ? AND number = ?",
            (novel_id, chapter_num),
        )
        if ch_rows:
            ch = dict(ch_rows[0])
            parts.append(f"\n## 当前章节: 第{chapter_num}章 {ch.get('title', '')}")
            parts.append(f"场景描述: {ch.get('scene_description', '')}")

            try:
                scene_chars = json.loads(ch.get("characters_in_scene", "[]") or "[]")
                if scene_chars:
                    parts.append(f"出场角色: {', '.join(scene_chars)}")
            except (json.JSONDecodeError, TypeError):
                pass

            try:
                plan_data = json.loads(ch.get("plan_data", "{}") or "{}")
                if plan_data:
                    if plan_data.get("emotional_temperature"):
                        parts.append(f"情感温度: {plan_data['emotional_temperature']}/100")
                    if plan_data.get("notes"):
                        parts.append(f"备注: {plan_data['notes']}")
            except (json.JSONDecodeError, TypeError):
                pass

    return "\n\n".join(parts)


async def _load_agent_rules(
    agent_id: str,
    novel_id: str | None,
    db: aiosqlite.Connection,
) -> list[str]:
    """加载 Agent 关联的 Rules，按 scope + priority 排序

    查询 agent_rules JOIN rules，返回格式化的规则文本列表。
    scope 排序: global → project → file → inline，同 scope 内 priority 越低越前。
    """
    rows = await db.execute_fetchall(
        """SELECT r.scope, r.priority, r.label, r.content
           FROM agent_rules ar
           JOIN rules r ON ar.rule_id = r.id
           WHERE ar.agent_id = ?
             AND r.enabled = 1
             AND (r.novel_id IS NULL OR r.novel_id = ?)
           ORDER BY
             CASE r.scope
               WHEN 'global' THEN 1
               WHEN 'project' THEN 2
               WHEN 'file' THEN 3
               WHEN 'inline' THEN 4
               ELSE 5
             END,
             r.priority ASC""",
        (agent_id, novel_id or ""),
    )
    if not rows:
        return []

    rules: list[str] = []
    scope_labels = {"global": "全局", "project": "项目", "file": "文件", "inline": "行内"}
    for r in rows:
        d = dict(r)
        scope = scope_labels.get(d.get("scope", ""), d.get("scope", ""))
        rules.append(f"### [{scope}] {d.get('label', '')}\n{d.get('content', '')}")
    return rules


def _build_system_prompt(
    agent: dict,
    skill: dict | None,
    rules: list[str] | None = None,
) -> str:
    """构建系统提示词 = Agent persona + Rules + Skill prompt_template"""
    parts = [agent.get("persona", "")]

    if rules:
        parts.append("---\n## 适用规则\n" + "\n".join(rules))

    if skill:
        template = skill.get("prompt_template", "")
        if template:
            parts.append(f"---\n## 当前技能: {skill.get('name', '')}\n{template}")

    return "\n\n".join(parts)


# ============================================================================
# 主入口
# ============================================================================


async def run_task_chat(
    *,
    novel_id: str,
    agent_id: str,
    instruction: str,
    skill_id: str | None = None,
    context_config: dict | None = None,
    chapter_num: int | None = None,
    model: str | None = None,
    task_id: str | None = None,
    cancel_event: asyncio.Event | None = None,
) -> AsyncGenerator[str, None]:
    """执行单次 Agent 任务对话，产出 SSE 事件流

    Yields:
        SSE 事件字符串 (data: {...}\n\n):
        - status_change: 状态变更
        - diff_chunk: 流式文本增量
        - complete: 任务完成
        - error: 任务失败
    """
    if task_id is None:
        task_id = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    status = "running"
    token_usage: dict[str, Any] | None = None
    full_response = ""

    # ── 持久化 running 状态 ──
    try:
        async with get_db() as db:
            await db.execute(
                "INSERT INTO task_history (id, novel_id, mode, agent_id, skill_id, "
                "instruction, status, started_at, created_at) "
                "VALUES (?, ?, 'chat', ?, ?, ?, 'running', ?, ?)",
                (task_id, novel_id, agent_id, skill_id, instruction, now, now),
            )
            await db.commit()
    except Exception as e:
        logger.warning("写入 task_history (running) 失败: %s", e)

    yield _event("status_change", task_id=task_id, status="running")

    try:
        async with get_db() as db:
            # ── 1. 加载 Agent ──
            agent = await _load_agent(agent_id, db)
            if not agent:
                yield _event(
                    "error",
                    task_id=task_id,
                    code="AGENT_NOT_FOUND",
                    message=f"Agent '{agent_id}' 不存在",
                )
                await _update_task_status(task_id, "failed", error="Agent 不存在")
                return

            # ── 2. 加载 Skill（可选）──
            skill = None
            if skill_id:
                skill = await _load_skill(skill_id, db)
                if not skill:
                    yield _event(
                        "error",
                        task_id=task_id,
                        code="SKILL_NOT_FOUND",
                        message=f"Skill '{skill_id}' 不存在",
                    )
                    await _update_task_status(task_id, "failed", error="Skill 不存在")
                    return

            # ── 3. 构建 Novel 上下文 ──
            novel_context = await _load_novel_context(novel_id, chapter_num, db)

            # ── 4. 加载 Agent Rules ──
            rules = await _load_agent_rules(agent_id, novel_id, db)

        # ── 5. 构建 Prompt ──
        system_prompt = _build_system_prompt(agent, skill, rules)

        user_message_parts = [instruction]
        if novel_context:
            user_message_parts.append(f"\n\n---\n## 写作上下文\n{novel_context}")
        if context_config:
            user_message_parts.append(
                f"\n\n---\n## 上下文配置\n{json.dumps(context_config, ensure_ascii=False, indent=2)}"
            )
        user_message = "\n\n".join(user_message_parts)

        yield _event("status_change", task_id=task_id, status="thinking",
                     message="正在调用 LLM...")

        # ── 5. 调用 LLM 流式生成 ──
        if is_mock():
            # Mock 模式：模拟流式输出
            mock_text = (
                "【AI 建议】\n\n"
                f"Agent [{agent.get('name', agent_id)}] 收到指令：\n"
                f"{instruction[:200]}\n\n"
                "这是一个 Mock 响应。在真实 LLM 模式下，这里将是 AI 生成的具体建议和修改。"
            )
            yield _event("diff_chunk", task_id=task_id, content=mock_text, index=0)
            full_response = mock_text
            token_usage = {"prompt_tokens": 100, "completion_tokens": len(mock_text), "total_tokens": 100 + len(mock_text)}
        else:
            client = _get_client()
            model_name = model or LLM_MODEL
            stream = await client.chat.completions.create(
                model=model_name,
                temperature=0.7,
                max_tokens=4096,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                stream=True,
                stream_options={"include_usage": True},
            )

            chunk_index = 0
            total_prompt_tokens = 0
            total_completion_tokens = 0
            async for chunk in stream:
                # 检查取消
                if cancel_event and cancel_event.is_set():
                    yield _event(
                        "error",
                        task_id=task_id,
                        code="CANCELLED",
                        message="任务已取消",
                    )
                    await _update_task_status(task_id, "cancelled")
                    return

                # 检查 usage（通常最后一个 chunk 带 usage）
                if hasattr(chunk, "usage") and chunk.usage:
                    total_prompt_tokens = chunk.usage.prompt_tokens or 0
                    total_completion_tokens = chunk.usage.completion_tokens or 0

                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta and delta.content:
                        full_response += delta.content
                        yield _event(
                            "diff_chunk",
                            task_id=task_id,
                            content=delta.content,
                            index=chunk_index,
                        )
                        chunk_index += 1

            if total_completion_tokens > 0:
                token_usage = {
                    "prompt_tokens": total_prompt_tokens,
                    "completion_tokens": total_completion_tokens,
                    "total_tokens": total_prompt_tokens + total_completion_tokens,
                }
            else:
                # fallback: 估算（token ≈ 字符数 / 2.5）
                est_prompt = len(system_prompt) + len(user_message)
                est_completion = len(full_response)
                token_usage = {
                    "prompt_tokens": est_prompt,
                    "completion_tokens": est_completion,
                    "total_tokens": est_prompt + est_completion,
                }

        # ── 6. 持久化完成状态 ──
        await _update_task_status(
            task_id,
            "completed",
            result=full_response,
            token_usage=token_usage,
            context_snapshot={
                "agent_id": agent_id,
                "skill_id": skill_id,
                "chapter_num": chapter_num,
                "context_config": context_config,
            },
        )

        yield _event(
            "complete",
            task_id=task_id,
            status="completed",
            token_usage=token_usage,
        )

    except Exception as e:
        logger.exception("task_chat 执行异常: %s", e)
        yield _event(
            "error",
            task_id=task_id,
            code="EXECUTION_ERROR",
            message=str(e),
        )
        await _update_task_status(task_id, "failed", error=str(e))


# ============================================================================
# 持久化辅助
# ============================================================================


async def _update_task_status(
    task_id: str,
    status: str,
    result: str | None = None,
    error: str | None = None,
    token_usage: dict | None = None,
    context_snapshot: dict | None = None,
) -> None:
    """更新 task_history 记录"""
    try:
        completed_at = (
            datetime.now(timezone.utc).isoformat()
            if status in ("completed", "failed", "cancelled")
            else None
        )
        async with get_db() as db:
            if result is not None:
                await db.execute(
                    "UPDATE task_history SET status = ?, result = ?, token_usage = ?, "
                    "context_snapshot = ?, completed_at = ? WHERE id = ?",
                    (
                        status,
                        json.dumps({"text": result}, ensure_ascii=False),
                        json.dumps(token_usage, ensure_ascii=False) if token_usage else None,
                        json.dumps(context_snapshot, ensure_ascii=False) if context_snapshot else None,
                        completed_at,
                        task_id,
                    ),
                )
            elif error is not None:
                await db.execute(
                    "UPDATE task_history SET status = ?, result = ?, completed_at = ? WHERE id = ?",
                    (
                        status,
                        json.dumps({"error": error}, ensure_ascii=False),
                        completed_at,
                        task_id,
                    ),
                )
            else:
                await db.execute(
                    "UPDATE task_history SET status = ?, completed_at = ? WHERE id = ?",
                    (status, completed_at, task_id),
                )
            await db.commit()
    except Exception as e:
        logger.warning("更新 task_history 失败: %s", e)
