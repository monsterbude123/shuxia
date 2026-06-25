"""写作引擎 API — 故事线 / 大纲 / 节拍表 / 设定 / 卷骨架 / 弧光 / 动线 / 一致性路由"""

from __future__ import annotations

import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from .writing_models import (
    CreateStorylineRequest,
    PatchStorylineRequest,
    PatchOutlineRequest,
    PatchSettingsRequest,
    PatchBeatSheetRequest,
    OutlineContent,
    OutlinePutRequest,
    VolumeUpdateRequest,
    ReorderRequest,
    CastAssignRequest,
    ArcCreateRequest,
    ArcUpdateRequest,
    TrailCreateRequest,
    TrailUpdateRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])


# ============================================================================
# Storyline CRUD
# ============================================================================


@router.post("/storylines/{novel_id}")
async def api_create_storyline(novel_id: str, req: CreateStorylineRequest):
    import aiosqlite, json, uuid
    from database import get_db
    sid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        await db.execute(
            "INSERT INTO storylines (id, novel_id, name, start_chapter, end_chapter, arc_type, milestones, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (sid, novel_id, req.name, req.start_chapter, req.end_chapter, req.arc_type,
             json.dumps(req.milestones, ensure_ascii=False), now))
        await db.commit()
    return {"success": True, "id": sid}


@router.patch("/storylines/{storyline_id}")
async def api_patch_storyline(storyline_id: str, req: PatchStorylineRequest):
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall("SELECT * FROM storylines WHERE id = ?", (storyline_id,))
        if not row:
            raise HTTPException(404, "Storyline 不存在")
        updates = {}
        if req.name is not None: updates["name"] = req.name
        if req.start_chapter is not None: updates["start_chapter"] = req.start_chapter
        if req.end_chapter is not None: updates["end_chapter"] = req.end_chapter
        if req.arc_type is not None: updates["arc_type"] = req.arc_type
        if req.milestones is not None: updates["milestones"] = json.dumps(req.milestones, ensure_ascii=False)
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [storyline_id]
            await db.execute(f"UPDATE storylines SET {set_clause} WHERE id = ?", vals)
            await db.commit()
    return {"success": True}


@router.delete("/storylines/{storyline_id}")
async def api_delete_storyline(storyline_id: str):
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        await db.execute("DELETE FROM storylines WHERE id = ?", (storyline_id,))
        await db.commit()
    return {"success": True}


# ============================================================================
# Outline CRUD
# ============================================================================


@router.patch("/outlines/{novel_id}")
async def api_patch_outline(novel_id: str, req: PatchOutlineRequest):
    """更新大纲"""
    import aiosqlite, json, uuid
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall("SELECT id FROM outlines WHERE novel_id = ?", (novel_id,))
        now = datetime.now(timezone.utc).isoformat()
        content_str = json.dumps(req.content, ensure_ascii=False)
        if row:
            await db.execute(
                "UPDATE outlines SET content = ?, updated_at = ? WHERE novel_id = ?",
                (content_str, now, novel_id))
        else:
            await db.execute(
                "INSERT INTO outlines (id, novel_id, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (uuid.uuid4().hex, novel_id, content_str, now, now))
        await db.commit()
    return {"success": True}


@router.get("/{novel_id}/outline")
async def api_get_outline(novel_id: str) -> dict[str, Any]:
    '''获取大纲'''
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT content FROM outlines WHERE novel_id = ?", (novel_id,))
        if not row:
            return {"content": {"volumes": []}}
        return {"content": json.loads(row[0]["content"])}


@router.put("/{novel_id}/outline")
async def api_put_outline(novel_id: str, req: OutlinePutRequest) -> dict[str, Any]:
    '''保存/更新大纲（UPSERT）'''
    import aiosqlite, json, uuid
    from database import get_db
    now = datetime.now(timezone.utc).isoformat()
    content_str = json.dumps(req.content.model_dump(), ensure_ascii=False)
    async with get_db() as db:
        await db.execute(
            "INSERT INTO outlines (id, novel_id, content, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(novel_id) DO UPDATE SET content = excluded.content, updated_at = excluded.updated_at",
            (uuid.uuid4().hex, novel_id, content_str, now, now))
        await db.commit()
    return {"success": True}


# ============================================================================
# Beat Sheet CRUD
# ============================================================================


@router.patch("/beat-sheets/{novel_id}")
async def api_patch_beat_sheet(novel_id: str, req: PatchBeatSheetRequest):
    import aiosqlite, json, uuid
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall("SELECT id FROM beat_sheets WHERE chapter_id = ?", (req.chapter_id,))
        now = datetime.now(timezone.utc).isoformat()
        beats_str = json.dumps(req.beats, ensure_ascii=False)
        if row:
            await db.execute("UPDATE beat_sheets SET beats = ? WHERE chapter_id = ?", (beats_str, req.chapter_id))
        else:
            await db.execute(
                "INSERT INTO beat_sheets (id, chapter_id, beats, created_at) VALUES (?, ?, ?, ?)",
                (uuid.uuid4().hex, req.chapter_id, beats_str, now))
        await db.commit()
    return {"success": True}


# ============================================================================
# 世界观设定更新
# ============================================================================


@router.patch("/novels/{novel_id}/settings")
async def api_patch_novel_settings(novel_id: str, req: PatchSettingsRequest):
    """更新 Novel 的禁忌词/文风约定/世界观信息"""
    import aiosqlite, json
    from database import get_db
    updates = {}
    if req.taboos is not None:
        updates["taboos"] = json.dumps(req.taboos, ensure_ascii=False)
    if req.style_convention is not None:
        updates["style_convention"] = json.dumps(req.style_convention, ensure_ascii=False)
    if req.world_info is not None:
        updates["world_info"] = json.dumps(req.world_info, ensure_ascii=False)
    if not updates:
        return {"success": False, "error": "没有可更新的字段"}
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        vals = list(updates.values()) + [novel_id]
        await db.execute(f"UPDATE novels SET {set_clause} WHERE id = ?", vals)
        await db.commit()
    return {"success": True}


# ============================================================================
# 分卷骨架（volume_skeletons 表）
# ============================================================================

_volume_migrated: set[str] = set()


async def _migrate_volumes_to_table(novel_id: str, db) -> None:
    """将 outlines.content.volumes 旧数据迁移到 volume_skeletons 表（幂等）"""
    if novel_id in _volume_migrated:
        return
    await db.execute("""
        CREATE TABLE IF NOT EXISTS volume_skeletons (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            volume_number INTEGER NOT NULL,
            title TEXT DEFAULT "",
            theme TEXT DEFAULT "",
            parts_data TEXT DEFAULT "[]",
            chapter_sequence TEXT DEFAULT "[]",
            hook_end TEXT DEFAULT "",
            position_index INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )""")
    row = await db.execute_fetchall(
        "SELECT COUNT(*) AS cnt FROM volume_skeletons WHERE novel_id = ?", (novel_id,))
    if row[0]["cnt"] > 0:
        _volume_migrated.add(novel_id)
        return
    outline_row = await db.execute_fetchall(
        "SELECT content FROM outlines WHERE novel_id = ?", (novel_id,))
    if not outline_row:
        _volume_migrated.add(novel_id)
        return
    volumes = json.loads(outline_row[0]["content"]).get("volumes", [])
    if not volumes:
        _volume_migrated.add(novel_id)
        return
    now_str = datetime.now(timezone.utc).isoformat()
    for idx, vol in enumerate(volumes):
        vol_num = vol.get("number", idx + 1)
        parts = vol.get("parts", [])
        ch_seq = [p.get("chapter_number", i + 1) for i, p in enumerate(parts)]
        await db.execute(
            "INSERT INTO volume_skeletons (id, novel_id, volume_number, title, "
            "theme, parts_data, chapter_sequence, hook_end, position_index, "
            "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, novel_id, vol_num,
             vol.get("title", "") or "",
             vol.get("theme", "") or "",
             json.dumps(parts, ensure_ascii=False),
             json.dumps(ch_seq, ensure_ascii=False),
             vol.get("hook_end", "") or "",
             idx, now_str, now_str))
    _volume_migrated.add(novel_id)


@router.get("/{novel_id}/volumes")
async def api_list_volumes(novel_id: str) -> dict[str, Any]:
    """列出所有卷骨架（按 position_index 排序）"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        await _migrate_volumes_to_table(novel_id, db)
        rows = await db.execute_fetchall(
            "SELECT id, volume_number, title, theme, parts_data, chapter_sequence, "
            "hook_end, position_index FROM volume_skeletons "
            "WHERE novel_id = ? ORDER BY position_index", (novel_id,))
        volumes = [{
            "id": r["id"],
            "number": r["volume_number"],
            "title": r["title"],
            "theme": r["theme"],
            "parts": json.loads(r["parts_data"] or "[]"),
            "chapter_sequence": json.loads(r["chapter_sequence"] or "[]"),
            "hook_end": r["hook_end"],
            "position_index": r["position_index"],
        } for r in rows]
    return {"volumes": volumes, "total": len(volumes)}


@router.get("/{novel_id}/volume/{vol_num}")
async def api_get_volume(novel_id: str, vol_num: int) -> dict[str, Any]:
    """获取指定卷骨架（从 volume_skeletons 表）"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        await _migrate_volumes_to_table(novel_id, db)
        row = await db.execute_fetchall(
            "SELECT id, volume_number, title, theme, parts_data, chapter_sequence, "
            "hook_end, position_index FROM volume_skeletons "
            "WHERE novel_id = ? AND volume_number = ?",
            (novel_id, vol_num))
        if not row:
            return {"volume": None}
        r = row[0]
    return {"volume": {
        "id": r["id"],
        "number": r["volume_number"],
        "title": r["title"],
        "theme": r["theme"],
        "parts": json.loads(r["parts_data"] or "[]"),
        "chapter_sequence": json.loads(r["chapter_sequence"] or "[]"),
        "hook_end": r["hook_end"],
        "position_index": r["position_index"],
    }}


@router.put("/{novel_id}/volume/{vol_num}")
async def api_put_volume(novel_id: str, vol_num: int, req: VolumeUpdateRequest) -> dict[str, Any]:
    """保存/更新指定卷骨架（UPSERT 到 volume_skeletons 表）"""
    import aiosqlite
    from database import get_db
    now_str = datetime.now(timezone.utc).isoformat()
    if vol_num < 1:
        raise HTTPException(status_code=400, detail="卷号必须 >= 1")
    async with get_db() as db:
        await _migrate_volumes_to_table(novel_id, db)
        existing = await db.execute_fetchall(
            "SELECT id, position_index FROM volume_skeletons "
            "WHERE novel_id = ? AND volume_number = ?",
            (novel_id, vol_num))
        parts_json = json.dumps(req.parts or [], ensure_ascii=False)
        ch_seq = req.chapter_sequence or [
            p.get("chapter_number", i + 1) for i, p in enumerate(req.parts or [])]
        ch_seq_json = json.dumps(ch_seq, ensure_ascii=False)
        vid = None
        if existing:
            vid = existing[0]["id"]
            await db.execute(
                "UPDATE volume_skeletons SET title = ?, theme = ?, parts_data = ?, "
                "chapter_sequence = ?, hook_end = ?, updated_at = ? WHERE id = ?",
                (req.title or "", req.theme or "", parts_json, ch_seq_json,
                 req.hook_end or "", now_str, vid))
        else:
            max_row = await db.execute_fetchall(
                "SELECT COALESCE(MAX(position_index), -1) AS mx "
                "FROM volume_skeletons WHERE novel_id = ?", (novel_id,))
            next_pos = (max_row[0]["mx"] or -1) + 1
            vid = uuid.uuid4().hex
            await db.execute(
                "INSERT INTO volume_skeletons (id, novel_id, volume_number, title, "
                "theme, parts_data, chapter_sequence, hook_end, position_index, "
                "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (vid, novel_id, vol_num, req.title or "", req.theme or "",
                 parts_json, ch_seq_json, req.hook_end or "",
                 next_pos, now_str, now_str))
        await db.commit()
    return {"success": True, "id": vid}


@router.post("/{novel_id}/volume/reorder")
async def api_reorder_volumes(novel_id: str, req: ReorderRequest) -> dict[str, Any]:
    """批量更新卷的 position_index（拖拽排序后调用）"""
    import aiosqlite
    from database import get_db
    if not req.volume_ids:
        raise HTTPException(status_code=400, detail="volume_ids 不能为空")
    now_str = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        for idx, vid in enumerate(req.volume_ids):
            await db.execute(
                "UPDATE volume_skeletons SET position_index = ?, updated_at = ? "
                "WHERE id = ? AND novel_id = ?",
                (idx, now_str, vid, novel_id))
        await db.commit()
    return {"success": True, "count": len(req.volume_ids)}


@router.post("/{novel_id}/volume/{vol_num}/cast-assign")
async def api_post_cast_assign(novel_id: str, vol_num: int, req: CastAssignRequest) -> dict[str, Any]:
    '''写入分卷角色分配（DELETE + INSERT）'''
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        await db.execute(
            "DELETE FROM chapter_cast WHERE novel_id = ? AND volume = ?",
            (novel_id, vol_num))
        for item in req.cast:
            await db.execute(
                "INSERT INTO chapter_cast (novel_id, volume, chapter, character_name, role) "
                "VALUES (?, ?, ?, ?, ?)",
                (novel_id, vol_num,
                 item.get("chapter", 0),
                 item.get("character_name", ""),
                 item.get("role", "")))
        await db.commit()
    return {"success": True, "count": len(req.cast)}


# ============================================================================
# 角色弧光 CRUD（character_arcs 表）
# ============================================================================


@router.get("/{novel_id}/arcs")
async def api_list_arcs(novel_id: str) -> dict[str, Any]:
    '''列出角色弧光'''
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM character_arcs WHERE novel_id = ? ORDER BY volume, character_name",
            (novel_id,))
        arcs = []
        for r in rows:
            d = dict(r)
            d["key_events"] = json.loads(d.get("key_events", "[]"))
            arcs.append(d)
    return {"arcs": arcs}


@router.post("/{novel_id}/arcs")
async def api_create_arc(novel_id: str, req: ArcCreateRequest) -> dict[str, Any]:
    '''创建角色弧光'''
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        await db.execute(
            "INSERT INTO character_arcs (id, novel_id, character_name, volume, start_state, end_state, key_events, arc_type) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (req.id, novel_id, req.character_name, req.volume,
             req.start_state, req.end_state,
             json.dumps(req.key_events, ensure_ascii=False),
             req.arc_type))
        await db.commit()
    return {"success": True, "id": req.id}


@router.put("/{novel_id}/arcs/{arc_id}")
async def api_update_arc(novel_id: str, arc_id: str, req: ArcUpdateRequest) -> dict[str, Any]:
    '''更新角色弧光'''
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM character_arcs WHERE id = ? AND novel_id = ?",
            (arc_id, novel_id))
        if not row:
            raise HTTPException(status_code=404, detail="弧光不存在")
        updates = {}
        if req.character_name is not None:
            updates["character_name"] = req.character_name
        if req.volume is not None:
            updates["volume"] = req.volume
        if req.start_state is not None:
            updates["start_state"] = req.start_state
        if req.end_state is not None:
            updates["end_state"] = req.end_state
        if req.key_events is not None:
            updates["key_events"] = json.dumps(req.key_events, ensure_ascii=False)
        if req.arc_type is not None:
            updates["arc_type"] = req.arc_type
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [arc_id]
            await db.execute(
                f"UPDATE character_arcs SET {set_clause} WHERE id = ?", vals)
            await db.commit()
    return {"success": True}


@router.delete("/{novel_id}/arcs/{arc_id}")
async def api_delete_arc(novel_id: str, arc_id: str) -> dict[str, Any]:
    '''删除角色弧光'''
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        cur = await db.execute(
            "DELETE FROM character_arcs WHERE id = ? AND novel_id = ?",
            (arc_id, novel_id))
        await db.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="弧光不存在")
    return {"success": True}


@router.post("/{novel_id}/arcs/{arc_id}/suggest")
async def api_suggest_arc_events(novel_id: str, arc_id: str) -> dict[str, Any]:
    """AI 建议角色弧光关键事件序列"""
    import aiosqlite, json, logging
    from database import get_db
    from infrastructure.ai.llm_client import chat_json

    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT * FROM character_arcs WHERE id = ? AND novel_id = ?",
            (arc_id, novel_id))
        if not row:
            raise HTTPException(status_code=404, detail="弧光不存在")
        arc = dict(row[0])
        arc["key_events"] = json.loads(arc.get("key_events", "[]"))

    system_prompt = (
        "你是一位专业的叙事设计师，擅长设计角色弧光（character arc）。"
        "请根据角色的起点状态、终点状态和弧光类型，为该角色设计关键事件序列。"
        "每个事件必须包含：chapter（章号，从1开始递增）、event（事件描述）、emotional_shift（情绪变化值，-100到100）。"
        "输出严格 JSON 格式：{\"events\": [{\"chapter\": N, \"event\": \"...\", \"emotional_shift\": N}]}"
    )
    user_message = (
        f"角色：{arc['character_name']}\n"
        f"弧光类型：{arc.get('arc_type', '未指定')}\n"
        f"起点状态：{arc['start_state']}\n"
        f"终点状态：{arc['end_state']}\n"
        f"已有关键事件：{json.dumps(arc['key_events'], ensure_ascii=False)}\n"
        f"请为卷{arc['volume']}中的该角色生成5-8个关键事件序列。"
    )
    try:
        result = await chat_json(system_prompt, user_message, mock_key="arc_suggest")
        events = result.get("events", [])
    except Exception as e:
        logger = logging.getLogger("shuxia.llm")
        logger.warning("弧光建议生成失败: %s", e, exc_info=True)
        events = []
    return {"events": events}


# ============================================================================
# 角色动线 CRUD（character_trails 表）
# ============================================================================


@router.get("/{novel_id}/trails")
async def api_list_trails(
    novel_id: str,
    volume: int | None = Query(None, description="按卷过滤"),
    character: str | None = Query(None, alias="character", description="按角色名过滤"),
) -> dict[str, Any]:
    '''列出角色动线，支持 ?volume=N&character=name'''
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        sql = "SELECT * FROM character_trails WHERE novel_id = ?"
        params: list[Any] = [novel_id]
        if volume is not None:
            sql += " AND volume = ?"
            params.append(volume)
        if character is not None:
            sql += " AND character_name = ?"
            params.append(character)
        sql += " ORDER BY volume, chapter, character_name"
        rows = await db.execute_fetchall(sql, params)
        trails = [dict(r) for r in rows]
    return {"trails": trails}


@router.post("/{novel_id}/trails")
async def api_create_trail(novel_id: str, req: TrailCreateRequest) -> dict[str, Any]:
    '''创建角色动线（id 自增）'''
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        cur = await db.execute(
            "INSERT INTO character_trails (novel_id, character_name, volume, chapter, location, location_key, event_summary, emotional_state) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (novel_id, req.character_name, req.volume, req.chapter,
             req.location, req.location_key, req.event_summary, req.emotional_state))
        await db.commit()
        new_id = cur.lastrowid
    return {"success": True, "id": new_id}


@router.put("/{novel_id}/trails/{trail_id}")
async def api_update_trail(novel_id: str, trail_id: int, req: TrailUpdateRequest) -> dict[str, Any]:
    '''更新角色动线'''
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM character_trails WHERE id = ? AND novel_id = ?",
            (trail_id, novel_id))
        if not row:
            raise HTTPException(status_code=404, detail="动线不存在")
        updates = {}
        if req.character_name is not None:
            updates["character_name"] = req.character_name
        if req.volume is not None:
            updates["volume"] = req.volume
        if req.chapter is not None:
            updates["chapter"] = req.chapter
        if req.location is not None:
            updates["location"] = req.location
        if req.location_key is not None:
            updates["location_key"] = req.location_key
        if req.event_summary is not None:
            updates["event_summary"] = req.event_summary
        if req.emotional_state is not None:
            updates["emotional_state"] = req.emotional_state
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [trail_id]
            await db.execute(
                f"UPDATE character_trails SET {set_clause} WHERE id = ?", vals)
            await db.commit()
    return {"success": True}


@router.delete("/{novel_id}/trails/{trail_id}")
async def api_delete_trail(novel_id: str, trail_id: int) -> dict[str, Any]:
    '''删除角色动线'''
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        cur = await db.execute(
            "DELETE FROM character_trails WHERE id = ? AND novel_id = ?",
            (trail_id, novel_id))
        await db.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="动线不存在")
    return {"success": True}


@router.post("/{novel_id}/trails/generate")
async def api_generate_trails(novel_id: str) -> dict[str, Any]:
    """ponytail: 遍历章节出场角色 → 批量生成动线"""
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        await db.execute("DELETE FROM character_trails WHERE novel_id = ?", (novel_id,))
        rows = await db.execute_fetchall(
            "SELECT number, characters_in_scene FROM chapters WHERE novel_id = ? ORDER BY number", (novel_id,))
        if not rows:
            return {"success": True, "count": 0}
        count = 0
        for r in rows:
            try:
                chars = json.loads(r["characters_in_scene"])
            except (json.JSONDecodeError, TypeError):
                chars = []
            for ch_name in chars:
                await db.execute(
                    "INSERT INTO character_trails (novel_id, character_name, volume, chapter, location, location_key, event_summary) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (novel_id, ch_name, 1, r["number"], "待定", "", ""))
                count += 1
        await db.commit()
    return {"success": True, "count": count}


# ============================================================================
# 全局搜索（chapters + documents）
# ============================================================================


@router.get("/{novel_id}/search")
async def api_global_search(
    novel_id: str,
    q: str = Query(..., description="搜索关键词", min_length=1),
) -> dict[str, Any]:
    '''全局搜索：章节草稿 + 亚文化包文档 + 故事线 + 角色弧光'''
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        chapter_rows = await db.execute_fetchall(
            "SELECT cd.chapter_id, c.number AS chapter_number, c.title AS chapter_title, "
            "SUBSTR(cd.content, 1, 300) AS snippet "
            "FROM chapter_drafts cd "
            "JOIN chapters c ON c.id = cd.chapter_id "
            "WHERE c.novel_id = ? AND cd.content LIKE ? "
            "ORDER BY cd.version DESC",
            (novel_id, f"%{q}%"))
        doc_rows = await db.execute_fetchall(
            "SELECT d.id, d.title, d.file, SUBSTR(d.content, 1, 300) AS snippet "
            "FROM documents d "
            "JOIN novels n ON n.subculture_package_id = d.package_id "
            "WHERE n.id = ? AND d.content LIKE ?",
            (novel_id, f"%{q}%"))
        storyline_rows = await db.execute_fetchall(
            "SELECT id, name, arc_type, SUBSTR(name, 1, 200) AS snippet "
            "FROM storylines "
            "WHERE novel_id = ? AND name LIKE ?",
            (novel_id, f"%{q}%"))
        arc_rows = await db.execute_fetchall(
            "SELECT id, character_name, arc_type, volume, "
            "SUBSTR(character_name || ' ' || arc_type, 1, 200) AS snippet "
            "FROM character_arcs "
            "WHERE novel_id = ? AND (character_name LIKE ? OR arc_type LIKE ?)",
            (novel_id, f"%{q}%", f"%{q}%"))
    return {
        "query": q,
        "chapters": [dict(r) for r in chapter_rows],
        "documents": [dict(r) for r in doc_rows],
        "storylines": [dict(r) for r in storyline_rows],
        "character_arcs": [dict(r) for r in arc_rows],
    }


# ============================================================================
# 一致性检查
# ============================================================================


@router.post("/{novel_id}/consistency-check")
async def api_consistency_check(novel_id: str) -> dict[str, Any]:
    '''检查：1)总纲卷数 vs outlines 卷数 2)伏笔状态 3)角色出场 vs chapter_cast'''
    import aiosqlite, json
    from database import get_db
    checks: list[dict[str, Any]] = []
    async with get_db() as db:
        # 1. 大纲卷数
        outline_row = await db.execute_fetchall(
            "SELECT content FROM outlines WHERE novel_id = ?", (novel_id,))
        if outline_row:
            outline = json.loads(outline_row[0]["content"] or "{}")
            outline_volumes = outline.get("volumes", [])
        else:
            outline_volumes = []
        outline_vol_count = len(outline_volumes)
        checks.append({
            "name": "大纲卷数",
            "passed": outline_vol_count > 0,
            "detail": f"大纲已定义 {outline_vol_count} 卷"
        })

        # 2. 伏笔 status=planted 数
        fs_rows = await db.execute_fetchall(
            "SELECT COUNT(*) AS cnt FROM foreshadows WHERE novel_id = ? AND status = 'planted'",
            (novel_id,))
        planted_count = fs_rows[0]["cnt"] if fs_rows else 0
        checks.append({
            "name": "未触发伏笔",
            "passed": planted_count == 0,
            "detail": f"planted 状态数={planted_count}"
        })

        # 3. 角色出场 vs chapter_cast 一致性
        ch_rows = await db.execute_fetchall(
            "SELECT c.number, c.characters_in_scene FROM chapters c WHERE c.novel_id = ? ORDER BY c.number",
            (novel_id,))
        cc_rows = await db.execute_fetchall(
            "SELECT volume, chapter, character_name FROM chapter_cast WHERE novel_id = ? ORDER BY volume, chapter",
            (novel_id,))
        cc_map: dict[int, set[str]] = {}
        for r in cc_rows:
            ch_num = r["chapter"]
            if ch_num not in cc_map:
                cc_map[ch_num] = set()
            cc_map[ch_num].add(r["character_name"])
        mismatches = []
        for r in ch_rows:
            ch_num = r["number"]
            scene_chars = set(json.loads(r["characters_in_scene"] or "[]"))
            cast_chars = cc_map.get(ch_num, set())
            only_in_scene = scene_chars - cast_chars
            only_in_cast = cast_chars - scene_chars
            if only_in_scene or only_in_cast:
                mismatches.append({
                    "chapter": ch_num,
                    "only_in_scene": list(only_in_scene),
                    "only_in_cast": list(only_in_cast),
                })
        checks.append({
            "name": "角色出场分配一致性",
            "passed": len(mismatches) == 0,
            "detail": f"不一致章节数={len(mismatches)}" if mismatches else "全部一致",
            "mismatches": mismatches,
        })

    all_passed = all(c["passed"] for c in checks)
    return {"passed": all_passed, "checks": checks}
