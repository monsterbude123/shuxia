"""写作引擎 API — 章节写作 + 管线状态 + 枚举 + 搜索路由"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from datetime import datetime, timezone

from engine.graph.supervisor import get_supervisor

from .writing_models import (
    ChapterWriteRequest,
    UpdateChapterRequest,
    EnumerateRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])


# ============================================================================
# 章节写作
# ============================================================================


@router.post("/chapters")
async def api_write_chapter(req: ChapterWriteRequest) -> dict[str, Any]:
    """触发章级写作图 → 11 Agent 全流程"""
    from engine.graph.chapter_writing_graph import run_chapter_writing

    # 获取 novel 的 subculture_package_id
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT subculture_package_id FROM novels WHERE id = ?",
            (req.novel_id,),
        )
        package_id = rows[0][0] if rows else ""

    result = await run_chapter_writing(
        novel_id=req.novel_id,
        chapter_number=req.chapter_number,
        scene_description=req.scene_description,
        characters_in_scene=req.characters_in_scene,
        chapter_title=req.chapter_title,
        subculture_package_id=package_id,
    )
    return result


@router.get("/chapters/{novel_id}/{chapter_number}")
async def api_get_chapter(novel_id: str, chapter_number: int) -> dict[str, Any]:
    """查询章稿 + 审查结果"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        chapter = await db.execute_fetchall(
            "SELECT * FROM chapters WHERE novel_id = ? AND number = ?",
            (novel_id, chapter_number),
        )
        if not chapter:
            raise HTTPException(404, "章节不存在")

        drafts = await db.execute_fetchall(
            "SELECT * FROM chapter_drafts WHERE chapter_id = ? "
            "ORDER BY version DESC LIMIT 5",
            (chapter[0]["id"],),
        )

        reviews = await db.execute_fetchall(
            "SELECT * FROM chapter_reviews WHERE chapter_id = ? "
            "ORDER BY revision_number DESC LIMIT 5",
            (chapter[0]["id"],),
        )

        beat = await db.execute_fetchall(
            "SELECT * FROM beat_sheets WHERE chapter_id = ?",
            (chapter[0]["id"],),
        )

    return {
        "chapter": dict(chapter[0]),
        "drafts": [dict(d) for d in drafts],
        "reviews": [dict(r) for r in reviews],
        "beat_sheet": dict(beat[0]) if beat else None,
    }


@router.patch("/chapters/{novel_id}/{chapter_number}")
async def api_update_chapter(novel_id: str, chapter_number: int, req: UpdateChapterRequest) -> dict[str, Any]:
    """更新章节内容 — 保存人工修改到最新草稿"""
    import aiosqlite
    from datetime import datetime, timezone
    from database import get_db
    now = datetime.now(timezone.utc).isoformat()
    word_count = len(req.content)

    async with get_db() as db:
        ch_rows = await db.execute_fetchall(
            "SELECT id FROM chapters WHERE novel_id = ? AND number = ?",
            (novel_id, chapter_number),
        )
        if not ch_rows:
            raise HTTPException(404, f"第 {chapter_number} 章不存在")
        chapter_id = ch_rows[0]["id"]

        if req.title is not None:
            await db.execute(
                "UPDATE chapters SET title = ?, updated_at = ? WHERE id = ?",
                (req.title, now, chapter_id),
            )

        draft_rows = await db.execute_fetchall(
            "SELECT id, version FROM chapter_drafts WHERE chapter_id = ? ORDER BY version DESC LIMIT 1",
            (chapter_id,),
        )

        if draft_rows:
            await db.execute(
                "UPDATE chapter_drafts SET content = ?, word_count = ?, created_at = ? WHERE id = ?",
                (req.content, word_count, now, draft_rows[0]["id"]),
            )
        else:
            import uuid
            draft_id = str(uuid.uuid4())[:12]
            await db.execute(
                "INSERT INTO chapter_drafts (id, chapter_id, version, content, word_count, created_at) "
                "VALUES (?, ?, 1, ?, ?, ?)",
                (draft_id, chapter_id, req.content, word_count, now),
            )

        await db.commit()

    return {"success": True, "word_count": word_count, "updated_at": now}


@router.post("/chapters/stream")
async def api_write_chapter_stream(req: ChapterWriteRequest):
    """SSE 流式章节写作 — 渐进产出 node 事件 + 正文分块"""
    import json
    from engine.graph.chapter_writing_graph import stream_chapter_writing

    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT subculture_package_id FROM novels WHERE id = ?",
            (req.novel_id,),
        )
        package_id = rows[0][0] if rows else ""

    async def _generate():
        try:
            async for evt in stream_chapter_writing(
                novel_id=req.novel_id,
                chapter_number=req.chapter_number,
                scene_description=req.scene_description,
                characters_in_scene=req.characters_in_scene,
                chapter_title=req.chapter_title,
                subculture_package_id=package_id,
            ):
                yield f"data: {json.dumps(evt, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'text': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================================
# 管线状态
# ============================================================================


@router.get("/pipeline/{novel_id}/state")
async def api_pipeline_state(novel_id: str) -> dict[str, Any]:
    """查询 Checkpoint 状态 — 用于中断续写"""
    supervisor = await get_supervisor()
    # 惰性初始化 plot_graph
    if supervisor.plot_graph is None:
        from engine.graph.plot_design_graph import register_plot_design
        await register_plot_design()

    from engine.graph.checkpoint import thread_config
    config = thread_config(novel_id)

    # 尝试获取最后状态
    try:
        graph = supervisor.plot_graph
        if graph:
            state = await graph.aget_state(config)
            if state and state.values:
                # ponytail: return values so frontend can restore state on refresh
                values = dict(state.values)
                # 若 graph 停在 interrupt_before 人工审阅，补充 human_review_paused
                if state.next == ("人工审阅",) and not values.get("human_review_paused"):
                    values["human_review_paused"] = True
                return {
                    "novel_id": novel_id,
                    "has_state": True,
                    "next": [str(n) for n in (state.next or [])],
                    "state_keys": list(values.keys()),
                    "state_values": values,
                }
        return {"novel_id": novel_id, "has_state": False}
    except Exception as e:
        return {"novel_id": novel_id, "has_state": False, "error": str(e)}


# ============================================================================
# Enumerate — SSE stream 5 plot candidates
# ============================================================================


@router.post("/novels/{novel_id}/enumerate")
async def api_enumerate_chapter(novel_id: str, req: EnumerateRequest):
    """Generate 5 alternative plot directions via SSE"""
    import aiosqlite, json, asyncio, re as _re
    from database import get_db
    from infrastructure.ai.llm_client import _get_client, LLM_MODEL

    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT title, taboos, style_convention, world_info FROM novels WHERE id = ?",
            (novel_id,))
        if not row:
            raise HTTPException(404, "Novel not found")
        novel = dict(row[0])

    taboos = json.loads(novel.get("taboos", "[]") or "[]")
    world_info = novel.get("world_info", "{}")

    prompt = (
        f"You are a plot designer. Generate 5 different plot directions for "
        f"chapter {req.chapter_number} of novel \"{novel.get('title', '')}\". "
        f"World info: {json.dumps(world_info, ensure_ascii=False)[:500]}\n"
        f"Taboos: {', '.join(taboos[:5])}\n\n"
        f"Output ONLY a JSON array with 5 objects, each with: summary, win_assessment (high/medium/low), risk_warning."
    )

    async def generate():
        client = _get_client()
        try:
            resp = await client.chat.completions.create(
                model=LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8, max_tokens=1500,
            )
            text = resp.choices[0].message.content or "[]"
            try:
                candidates = json.loads(text)
            except Exception:
                m = _re.search(r'\[.*\]', text, _re.DOTALL)
                candidates = json.loads(m.group(0)) if m else []
            for i, c in enumerate(candidates[:5]):
                yield f"data: {json.dumps({'index': i+1, 'candidate': c}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.1)
        except Exception:
            mock = [{"summary": f"Candidate {i+1}: placeholder (LLM unavailable)", "win_assessment": "medium", "risk_warning": "Minimal risk path"} for i in range(5)]
            for i, c in enumerate(mock):
                yield f"data: {json.dumps({'index': i+1, 'candidate': c}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.1)
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


# ============================================================================
# 全文搜索（章节）
# ============================================================================


@router.get("/novels/{novel_id}/search")
async def api_search_chapters(novel_id: str, q: str = Query(..., description="搜索关键词")):
    """全文搜索章节内容"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            """SELECT c.number, c.title, cd.content
               FROM chapter_drafts cd
               JOIN chapters c ON c.id = cd.chapter_id
               WHERE c.novel_id = ?
                 AND cd.version = (
                   SELECT MAX(cd2.version) FROM chapter_drafts cd2
                   WHERE cd2.chapter_id = cd.chapter_id
                 )
                 AND cd.content LIKE ?
               ORDER BY c.number""",
            (novel_id, f"%{q}%"),
        )

        results = []
        for r in rows:
            content = r["content"]
            idx = content.lower().find(q.lower())
            start = max(0, idx - 40)
            end = min(len(content), idx + len(q) + 40)
            snippet = content[start:end]
            if start > 0:
                snippet = "..." + snippet
            if end < len(content):
                snippet = snippet + "..."

            results.append({
                "chapter_number": r["number"],
                "chapter_title": r["title"] or "",
                "snippet": snippet,
                "match_position": idx - start + (3 if start > 0 else 0),
            })

    return {"novel_id": novel_id, "query": q, "total": len(results), "results": results}
