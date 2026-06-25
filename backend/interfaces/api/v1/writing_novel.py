"""写作引擎 API — Novel 管理 + 剧情设计路由"""

from __future__ import annotations

import logging
import json
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from engine.graph.supervisor import (
    get_supervisor,
    WritingResponse,
)
from engine.graph.subculture_importer import create_novel_with_subculture

from .writing_models import (
    CreateNovelRequest,
    DesignConfirmRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])


@router.get("/_ping")
async def _ping():
    return {"ping": "pong"}


# ============================================================================
# Novel 管理
# ============================================================================


@router.post("/novels")
async def api_create_novel(req: CreateNovelRequest) -> dict[str, Any]:
    """创建 Novel → 调用 SubcultureWorldImporter 导入亚文化包世界"""
    result = await create_novel_with_subculture(
        title=req.title,
        package_id=req.package_id,
        novel_id=req.novel_id,
    )
    if not result.get("success"):
        raise HTTPException(400, detail=result.get("error", "创建失败"))
    return result


@router.post("/novels/{novel_id}/reimport")
async def api_reimport_novel(novel_id: str):
    """重新从亚文化包导入世界观到已有 Novel。
    用于亚文化包内容更新后刷新 Novel 的 taboos/style/characters/world_info。
    """
    import aiosqlite, json
    from database import get_db
    from engine.graph.subculture_importer import create_novel_with_subculture

    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT title, subculture_package_id FROM novels WHERE id = ?", (novel_id,)
        )
        if not row:
            raise HTTPException(status_code=404, detail="Novel 不存在")
        title = row[0]["title"]
        package_id = row[0]["subculture_package_id"]

    result = await create_novel_with_subculture(
        title=title,
        package_id=package_id,
        novel_id=novel_id,
    )
    return result


@router.get("/novels")
async def api_list_novels() -> dict[str, Any]:
    """列出所有 Novel"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT n.id, n.title, n.subculture_package_id, n.genre_pack_id, n.status, "
            "n.created_at, n.updated_at, "
            "(SELECT COUNT(*) FROM chapters WHERE novel_id = n.id) AS chapter_count, "
            "(SELECT COUNT(*) FROM chapters WHERE novel_id = n.id AND status = 'completed') AS completed_chapters, "
            "(SELECT COALESCE(SUM(cd.word_count), 0) FROM chapters c "
            " JOIN chapter_drafts cd ON cd.chapter_id = c.id "
            " WHERE c.novel_id = n.id) AS total_words "
            "FROM novels n ORDER BY n.created_at DESC"
        )
        novels = [dict(r) for r in rows]

    return {"total": len(novels), "novels": novels}


@router.delete("/novels/{novel_id}")
async def api_delete_novel(novel_id: str):
    """Delete a novel and all its associated data (cascade)."""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        cursor = await db.execute("SELECT id FROM novels WHERE id = ?", (novel_id,))
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail={
                "success": False, "message": f"小说 {novel_id} 不存在",
                "code": "NOT_FOUND", "details": None
            })
        await db.execute("DELETE FROM novels WHERE id = ?", (novel_id,))
        await db.commit()
        return {"success": True}


@router.patch("/novels/{novel_id}")
async def api_update_novel(novel_id: str, req: dict):
    """Update novel fields: taboos, style_convention, world_info."""
    import aiosqlite, json
    from database import get_db
    allowed_fields = {"taboos", "style_convention", "world_info"}
    async with get_db() as db:
        updated = []
        for field in ["taboos", "style_convention", "world_info"]:
            if field not in req or field not in allowed_fields:
                continue
            val = req[field]
            if isinstance(val, (dict, list)):
                val = json.dumps(val, ensure_ascii=False)
            await db.execute(
                "UPDATE novels SET {} = ?, updated_at = datetime('now') WHERE id = ?".format(field),
                (val, novel_id),
            )
            updated.append(field)
        await db.commit()
        return {"ok": True, "updated": updated}


@router.get("/novels/{novel_id}/context")
async def api_novel_context(novel_id: str) -> dict[str, Any]:
    """获取 Novel 的完整写作上下文 — 宪法/文风/角色/伏笔"""
    import aiosqlite
    import json as _json
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT * FROM novels WHERE id = ?", (novel_id,)
        )
        if not row:
            raise HTTPException(404, "Novel 不存在")

        novel_data = dict(row[0])

        # 章节列表
        ch_rows = await db.execute_fetchall(
            "SELECT id, number, title, status, created_at "
            "FROM chapters WHERE novel_id = ? ORDER BY number",
            (novel_id,),
        )
        chapters = [dict(r) for r in ch_rows]

        # 伏笔（从 novels 表的 foreshadows 列取）
        foreshadows = []
        try:
            fs_raw = novel_data.get("foreshadows", "[]") or "[]"
            foreshadows = _json.loads(fs_raw)
        except Exception:
            pass

    return {
        "novel_id": novel_id,
        "title": novel_data.get("title", ""),
        "status": novel_data.get("status", ""),
        "taboos": _json.loads(novel_data.get("taboos", "[]") or "[]"),
        "style_convention": _json.loads(novel_data.get("style_convention", "{}") or "{}"),
        "characters": _json.loads(novel_data.get("characters", "[]") or "[]"),
        "world_info": _json.loads(novel_data.get("world_info", "{}") or "{}"),
        "genre_pack_id": novel_data.get("genre_pack_id", ""),
        "subculture_package_id": novel_data.get("subculture_package_id", ""),
        "chapters": chapters,
        "foreshadows": foreshadows,
    }


# ============================================================================
# 剧情设计
# ============================================================================


@router.post("/design")
async def api_trigger_design(req: DesignConfirmRequest) -> WritingResponse:
    """触发剧情设计图 — 走 7 Agent → interrupt"""
    supervisor = await get_supervisor()  # 惰性编译 PlotDesignGraph + ChapterWritingGraph
    return await supervisor.handle_request({
        "action": "design_plot",
        "novel_id": req.novel_id,
    })


@router.post("/design/{novel_id}/confirm")
async def api_confirm_design(novel_id: str, req: DesignConfirmRequest) -> WritingResponse:
    """确认/取消剧情设计 — resume 或 cancel"""
    from engine.graph.plot_design_graph import resume_plot_design

    result = await resume_plot_design(novel_id, confirmed=req.confirmed, feedback=req.feedback)
    return WritingResponse(
        success=result["status"] != "cancelled",
        graph_used="plot_design",
        thread_id=f"novel-{novel_id}",
        status=result["status"],
        result=result.get("state"),
        error=result.get("error"),
    )


@router.post("/design/stream")
async def api_design_stream(req: DesignConfirmRequest):
    """SSE 流式剧情设计 — 逐节点产出事件 + interrupt 通知"""
    import json
    from engine.graph.plot_design_graph import stream_plot_design

    novel_id = req.novel_id

    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT title, subculture_package_id, genre_pack_id FROM novels WHERE id = ?",
            (novel_id,),
        )
        if not rows:
            async def _err():
                yield f"data: {json.dumps({'event': 'error', 'text': 'Novel 不存在'}, ensure_ascii=False)}\n\n"
            return StreamingResponse(_err(), media_type="text/event-stream")
        r = rows[0]
        title = r["title"]
        package_id = r["subculture_package_id"] or ""
        genre_id = r["genre_pack_id"]

    async def _generate():
        try:
            async for evt in stream_plot_design(
                novel_id=novel_id,
                novel_title=title,
                subculture_package_id=package_id,
                genre_pack_id=genre_id,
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
# 设计管线提示词预览
# ============================================================================


@router.get("/design/prompts")
async def api_design_prompts() -> dict[str, Any]:
    """返回剧情设计管线 6 个 Agent 的系统提示词——供用户执行前预览
    ponytail: 优先从 CPMS 获取，回退到硬编码
    """
    from infrastructure.ai.cpms import get_cpms
    cpms = get_cpms()

    node_map = [
        ("plot_outline", "outline", "大纲规划师"),
        ("plot_storyline", "storyline", "故事线设计师"),
        ("plot_foreshadow", "foreshadow", "伏笔设计师"),
        ("plot_cast_rel", "cast_rel", "角色关系分析师"),
        ("plot_world_check", "world_check", "世界观校验师"),
        ("plot_beat_allocate", "beat_allocate", "节拍分配器"),
    ]

    steps = []
    for cpms_key, step_id, title in node_map:
        node = cpms.get(cpms_key)
        system_prompt = node.system_prompt if node else ""
        steps.append({"id": step_id, "title": title, "system_prompt": system_prompt})

    return {"steps": steps}
