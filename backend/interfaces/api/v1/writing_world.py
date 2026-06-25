"""写作引擎 API — 角色 / 伏笔 / 角色关系 / AI 建议路由"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone

from engine.foreshadow_service import (
    compute_foreshadow_stats,
    generate_seeding_plan,
)

from .writing_models import (
    CreateForeshadowRequest,
    PatchForeshadowRequest,
    CreateCastRelationRequest,
    PatchCastRelationRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])


# ============================================================================
# 角色 查询
# ============================================================================


@router.get("/novels/{novel_id}/characters")
async def api_get_characters(novel_id: str) -> dict[str, Any]:
    """获取 Novel 的角色列表"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        # 从 novels.characters 读取导入的角色列表
        novel_row = await db.execute_fetchall(
            "SELECT characters FROM novels WHERE id = ?", (novel_id,)
        )
        imported_chars = []
        if novel_row and novel_row[0]["characters"]:
            try:
                imported_chars = json.loads(novel_row[0]["characters"])
            except Exception:
                pass

        # 从 cast_relations 读取设计阶段的角色关系
        rows = await db.execute_fetchall(
            "SELECT * FROM cast_relations WHERE novel_id = ? ORDER BY character_name",
            (novel_id,)
        )
        cast_relations = [dict(r) for r in rows]
    return {
        "novel_id": novel_id,
        "characters": imported_chars,           # 从亚文化包导入的角色
        "cast_relations": cast_relations,       # 剧情设计产出的角色关系
    }


# ============================================================================
# 伏笔 查询 / 统计 / 播种
# ============================================================================


@router.get("/novels/{novel_id}/foreshadows")
async def api_get_foreshadows(novel_id: str) -> dict[str, Any]:
    """获取 Novel 的伏笔列表"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM foreshadows WHERE novel_id = ? ORDER BY planted_chapter",
            (novel_id,)
        )
        foreshadows = [dict(r) for r in rows]
    return {"novel_id": novel_id, "foreshadows": foreshadows}


@router.get("/{novel_id}/foreshadows/stats")
async def api_foreshadow_stats(novel_id: str) -> dict[str, Any]:
    """伏笔统计摘要：by_status, by_category, by_volume, coverage"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        stats = await compute_foreshadow_stats(novel_id, db)
    return {"novel_id": novel_id, **stats}


@router.post("/{novel_id}/foreshadows/seeding-plan")
async def api_foreshadow_seeding_plan(novel_id: str) -> dict[str, Any]:
    """AI 伏笔播种计划：返回每卷目标数 + 分类建议"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        plan = await generate_seeding_plan(novel_id, db)
    return {"novel_id": novel_id, "plan": plan}


# ============================================================================
# 伏笔 CRUD
# ============================================================================


@router.post("/foreshadows/{novel_id}")
async def api_create_foreshadow(novel_id: str, req: CreateForeshadowRequest):
    import aiosqlite, uuid
    from database import get_db
    fid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        await db.execute(
            "INSERT INTO foreshadows (id, novel_id, description, planted_chapter, trigger_chapter, resolved_chapter, status, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (fid, novel_id, req.description, req.planted_chapter, req.trigger_chapter, req.resolved_chapter, req.status, now))
        await db.commit()
    return {"success": True, "id": fid}


@router.patch("/foreshadows/{foreshadow_id}")
async def api_patch_foreshadow(foreshadow_id: str, req: PatchForeshadowRequest):
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall("SELECT * FROM foreshadows WHERE id = ?", (foreshadow_id,))
        if not row:
            raise HTTPException(404, "Foreshadow 不存在")
        updates = {k: v for k, v in req.model_dump(exclude_none=True).items()}
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [foreshadow_id]
            await db.execute(f"UPDATE foreshadows SET {set_clause} WHERE id = ?", vals)
            await db.commit()
    return {"success": True}


@router.delete("/foreshadows/{foreshadow_id}")
async def api_delete_foreshadow(foreshadow_id: str):
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        await db.execute("DELETE FROM foreshadows WHERE id = ?", (foreshadow_id,))
        await db.commit()
    return {"success": True}


# ============================================================================
# 角色关系 CRUD
# ============================================================================


@router.post("/cast-relations/{novel_id}")
async def api_create_cast_relation(novel_id: str, req: CreateCastRelationRequest):
    import aiosqlite, json, uuid
    from database import get_db
    cid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        await db.execute(
            "INSERT INTO cast_relations (id, novel_id, character_name, relations, created_at, updated_at) VALUES (?,?,?,?,?,?)",
            (cid, novel_id, req.character_name, json.dumps(req.relations, ensure_ascii=False), now, now))
        await db.commit()
    return {"success": True, "id": cid}


@router.patch("/cast-relations/{relation_id}")
async def api_patch_cast_relation(relation_id: str, req: PatchCastRelationRequest):
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall("SELECT * FROM cast_relations WHERE id = ?", (relation_id,))
        if not row:
            raise HTTPException(404, "Cast relation 不存在")
        updates = {}
        if req.character_name is not None: updates["character_name"] = req.character_name
        if req.relations is not None: updates["relations"] = json.dumps(req.relations, ensure_ascii=False)
        if updates:
            updates["updated_at"] = datetime.now(timezone.utc).isoformat()
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [relation_id]
            await db.execute(f"UPDATE cast_relations SET {set_clause} WHERE id = ?", vals)
            await db.commit()
    return {"success": True}


@router.delete("/cast-relations/{relation_id}")
async def api_delete_cast_relation(relation_id: str):
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        await db.execute("DELETE FROM cast_relations WHERE id = ?", (relation_id,))
        await db.commit()
    return {"success": True}


# ============================================================================
# AI 写作建议
# ============================================================================


@router.get("/{novel_id}/suggestions")
async def api_writing_suggestions(novel_id: str) -> dict[str, Any]:
    """返回 AI 写作建议（基于真实数据规则分析，非 mock）。

    检测项（Spec §4.3-M / v0.2.1 §2.3-N）：
    - 伏笔未回收：planted 状态超过阈值章数未 resolved
    - 角色长期未出场：连续 5+ 章未出现
    - 上下文空洞：章节无出场角色
    - 词频异常：某词在单章出现 5+ 次
    """
    import aiosqlite
    from database import get_db
    suggestions: list[dict[str, Any]] = []

    async with get_db() as db:
        # ── 0. 校验 Novel 存在 ──
        novel_rows = await db.execute_fetchall(
            "SELECT id, characters FROM novels WHERE id = ?", (novel_id,)
        )
        if not novel_rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

        # ── 1. 当前最大章号 ──
        ch_rows = await db.execute_fetchall(
            "SELECT MAX(number) AS max_ch FROM chapters WHERE novel_id = ?", (novel_id,)
        )
        current_chapter = ch_rows[0]["max_ch"] if ch_rows and ch_rows[0]["max_ch"] else 0

        # ── 2. 伏笔未回收 ──
        fs_rows = await db.execute_fetchall(
            "SELECT id, description, planted_chapter, resolved_chapter, status "
            "FROM foreshadows WHERE novel_id = ? AND status != 'resolved'",
            (novel_id,),
        )
        for fs in fs_rows:
            gap = current_chapter - (fs["planted_chapter"] or 0)
            if gap >= 5:
                suggestions.append({
                    "type": "foreshadow_stale",
                    "foreshadow_id": fs["id"],
                    "message": f"伏笔#{fs['id']} '{fs['description']}' 已 {gap} 章未回收"
                        + (f"（第{fs['planted_chapter']}章布设）" if fs["planted_chapter"] else ""),
                })

        # ── 3. 角色长期未出场 ──
        novel_characters = []
        try:
            chars_json = novel_rows[0]["characters"] or "[]"
            novel_characters = json.loads(chars_json) if isinstance(chars_json, str) else chars_json
        except (json.JSONDecodeError, TypeError):
            pass

        ch_all = await db.execute_fetchall(
            "SELECT number, characters_in_scene FROM chapters "
            "WHERE novel_id = ? ORDER BY number",
            (novel_id,),
        )
        for char in novel_characters:
            cname = char.get("name") if isinstance(char, dict) else str(char)
            if not cname:
                continue
            last_seen = 0
            for ch in ch_all:
                try:
                    in_scene = json.loads(ch["characters_in_scene"]) if ch["characters_in_scene"] else []
                except (json.JSONDecodeError, TypeError):
                    in_scene = []
                if cname in in_scene:
                    last_seen = ch["number"]
            gap = current_chapter - last_seen if current_chapter else 0
            if gap >= 5:
                suggestions.append({
                    "type": "character_absent",
                    "character_name": cname,
                    "message": f"角色'{cname}'已连续 {gap} 章未出场"
                        + (f"（最后出场：第{last_seen}章）" if last_seen else "（尚未出场）"),
                })

        # ── 4. 上下文空洞 + 词频异常（扫描草稿）──
        draft_rows = await db.execute_fetchall(
            "SELECT cd.content, c.number FROM chapter_drafts cd "
            "JOIN chapters c ON c.id = cd.chapter_id "
            "WHERE c.novel_id = ? ORDER BY c.number",
            (novel_id,),
        )
        # 上下文空洞：章节无出场角色
        for ch in ch_all:
            try:
                in_scene = json.loads(ch["characters_in_scene"]) if ch["characters_in_scene"] else []
            except (json.JSONDecodeError, TypeError):
                in_scene = []
            if not in_scene:
                suggestions.append({
                    "type": "context_hole",
                    "chapter": ch["number"],
                    "message": f"第{ch['number']}章无出场角色，上下文空洞",
                })

        # 词频异常：单章某词出现 5+ 次（仅统计 2 字以上词）
        word_freq_threshold = 5
        for dr in draft_rows:
            content = dr["content"] or ""
            ch_num = dr["number"]
            # 简单二元词组统计（避免分词依赖）
            from collections import Counter
            tokens = [content[i:i + 2] for i in range(len(content) - 1)]
            counter = Counter(tokens)
            for word, cnt in counter.most_common(5):
                if cnt >= word_freq_threshold and word.strip():
                    suggestions.append({
                        "type": "word_frequency",
                        "word": word,
                        "count": cnt,
                        "chapter": ch_num,
                        "message": f"'{word}' 在第{ch_num}章出现 {cnt} 次，建议替换",
                    })
                    break  # 每章只报最高频词

    return {"suggestions": suggestions}
