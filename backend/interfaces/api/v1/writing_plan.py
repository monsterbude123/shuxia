"""写作引擎 API — 章节规划 + 上下文配置 + 快照路由"""

from __future__ import annotations

import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from engine.context.builder import build_context

from .writing_models import (
    ChapterPlanPutRequest,
    SnapshotRequest,
    ChapterContextConfigRequest,
    NovelSnapshotRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])


# ============================================================================
# v0.5: Chapter Plan CRUD — 存储章节 8 维规划数据
# ============================================================================


@router.get("/{novel_id}/chapter/{chapter_number}/plan")
async def api_get_chapter_plan(novel_id: str, chapter_number: int) -> dict[str, Any]:
    """获取章节8维规划"""
    try:
        import aiosqlite, json
        from database import get_db
        async with get_db() as db:
            ch_rows = await db.execute_fetchall(
                "SELECT id, title, scene_description, characters_in_scene "
                "FROM chapters WHERE novel_id = ? AND number = ?",
                (novel_id, chapter_number))
        if not ch_rows:
            return {"chapter_title": "", "scene_description": "", "beats": [], "characters_in_scene": [], "foreshadow_ids": [], "emotional_temperature": 50, "is_action": False, "pacing_density": 50, "notes": ""}
        ch = ch_rows[0]
        beat_rows = await db.execute_fetchall(
            "SELECT beats FROM beat_sheets WHERE chapter_id = ?", (ch["id"],))
        beats_data = json.loads(beat_rows[0]["beats"]) if beat_rows else {}
        beats = beats_data.get("beats", []) if isinstance(beats_data, dict) else []
        plan_data = {}
        try:
            pd_rows = await db.execute_fetchall(
                "SELECT plan_data FROM chapters WHERE id = ?", (ch["id"],))
            if pd_rows and pd_rows[0]["plan_data"]:
                plan_data = json.loads(pd_rows[0]["plan_data"])
        except Exception:
            pass
        return {
            "chapter_title": ch["title"],
            "scene_description": ch["scene_description"] or "",
            "beats": beats,
            "characters_in_scene": json.loads(ch["characters_in_scene"] or "[]"),
            "foreshadow_ids": plan_data.get("foreshadow_ids", []),
            "emotional_temperature": plan_data.get("emotional_temperature", 50),
            "is_action": plan_data.get("is_action", False),
            "pacing_density": plan_data.get("pacing_density", 50),
            "notes": plan_data.get("notes", ""),
            "positioning": plan_data.get("positioning", ""),
            "spacetime": plan_data.get("spacetime", {"time": "", "location": "", "atmosphere": ""}),
            "world_deps": plan_data.get("world_deps", []),
            "plot": plan_data.get("plot", {"core_event": "", "conflict": "", "twist": ""}),
            "bridges": plan_data.get("bridges", {"from_prev": "", "to_next": ""}),
            "tech_tree": plan_data.get("tech_tree", ""),
        }
    except Exception as e:
        return {"chapter_title": "", "scene_description": "", "beats": [], "characters_in_scene": [],
                "foreshadow_ids": [], "emotional_temperature": 50, "is_action": False,
                "pacing_density": 50, "notes": "",
                "positioning": "", "spacetime": {"time": "", "location": "", "atmosphere": ""},
                "world_deps": [], "plot": {"core_event": "", "conflict": "", "twist": ""},
                "bridges": {"from_prev": "", "to_next": ""}, "tech_tree": "",
                "_error": str(e)}


async def api_put_chapter_plan(novel_id: str, chapter_number: int, req: ChapterPlanPutRequest) -> dict[str, Any]:
    """保存章节 8 维规划"""
    import aiosqlite, json, uuid
    from database import get_db
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()

    async with get_db() as db:
        ch_rows = await db.execute_fetchall(
            "SELECT id FROM chapters WHERE novel_id = ? AND number = ?",
            (novel_id, chapter_number))
        if not ch_rows:
            # 自动创建章节记录
            ch_id = str(uuid.uuid4())[:12]
            await db.execute(
                "INSERT INTO chapters (id, novel_id, number, title, scene_description, "
                "characters_in_scene, status, plan_data, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)",
                (ch_id, novel_id, chapter_number, req.chapter_title or "",
                 req.scene_description, json.dumps(req.characters_in_scene, ensure_ascii=False),
                 json.dumps({
                     "foreshadow_ids": req.foreshadow_ids,
                     "emotional_temperature": req.emotional_temperature,
                     "is_action": req.is_action,
                     "pacing_density": req.pacing_density,
                     "notes": req.notes,
                     "positioning": req.positioning,
                     "spacetime": req.spacetime,
                     "world_deps": req.world_deps,
                     "plot": req.plot,
                     "bridges": req.bridges,
                     "tech_tree": req.tech_tree,
                 }, ensure_ascii=False),
                 now, now))
        else:
            ch_id = ch_rows[0]["id"]
            plan_data = json.dumps({
                "foreshadow_ids": req.foreshadow_ids,
                "emotional_temperature": req.emotional_temperature,
                "is_action": req.is_action,
                "pacing_density": req.pacing_density,
                "notes": req.notes,
                "positioning": req.positioning,
                "spacetime": req.spacetime,
                "world_deps": req.world_deps,
                "plot": req.plot,
                "bridges": req.bridges,
                "tech_tree": req.tech_tree,
            }, ensure_ascii=False)
            updates = {
                "scene_description": req.scene_description,
                "characters_in_scene": json.dumps(req.characters_in_scene, ensure_ascii=False),
                "plan_data": plan_data,
                "updated_at": now,
            }
            if req.chapter_title is not None:
                updates["title"] = req.chapter_title
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [ch_id]
            await db.execute(
                f"UPDATE chapters SET {set_clause} WHERE id = ?", vals)

        # 同步 beat_sheets
        if req.beats:
            existing = await db.execute_fetchall(
                "SELECT id FROM beat_sheets WHERE chapter_id = ?", (ch_id,))
            beats_json = json.dumps(req.beats, ensure_ascii=False)
            if existing:
                await db.execute(
                    "UPDATE beat_sheets SET beats = ?, created_at = ? WHERE chapter_id = ?",
                    (beats_json, now, ch_id))
            else:
                await db.execute(
                    "INSERT INTO beat_sheets (id, chapter_id, beats, created_at) VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4())[:12], ch_id, beats_json, now))
        await db.commit()

    return {"success": True, "chapter_number": chapter_number}


# ============================================================================
# Chapter Context API — 上下文配置与快照管理
# ============================================================================


@router.post("/{novel_id}/chapter/{chapter_num}/context/snapshot")
async def api_create_context_snapshot(novel_id: str, chapter_num: int, req: SnapshotRequest) -> dict[str, Any]:
    """将当前活跃上下文配置保存为命名快照"""
    import aiosqlite, json, uuid
    from database import get_db
    now = datetime.now(timezone.utc).isoformat()

    async with get_db() as db:
        active = await db.execute_fetchall(
            "SELECT context_config FROM context_snapshots WHERE novel_id = ? AND chapter_num = ? AND label = '_active'",
            (novel_id, chapter_num),
        )
        if not active:
            raise HTTPException(404, "当前章节无活跃上下文配置，请先保存上下文配置")

        config_json = active[0]["context_config"]
        snap_id = uuid.uuid4().hex
        await db.execute(
            "INSERT INTO context_snapshots (id, novel_id, chapter_num, label, context_config, prompt_preview, created_at) "
            "VALUES (?, ?, ?, ?, ?, NULL, ?)",
            (snap_id, novel_id, chapter_num, req.label, config_json, now),
        )
        await db.commit()

    return {"snapshot_id": snap_id, "label": req.label}


@router.get("/{novel_id}/context/snapshots")
async def api_list_context_snapshots(
    novel_id: str,
    chapter_num: int | None = Query(None, description="按章节过滤"),
) -> dict[str, Any]:
    """列出 Novel 的所有上下文快照（不含 _active），可选按章节过滤"""
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        if chapter_num is not None:
            rows = await db.execute_fetchall(
                "SELECT id, chapter_num, label, context_config, created_at "
                "FROM context_snapshots "
                "WHERE novel_id = ? AND chapter_num = ? AND label != '_active' "
                "ORDER BY created_at DESC",
                (novel_id, chapter_num),
            )
        else:
            rows = await db.execute_fetchall(
                "SELECT id, chapter_num, label, context_config, created_at "
                "FROM context_snapshots "
                "WHERE novel_id = ? AND label != '_active' "
                "ORDER BY created_at DESC",
                (novel_id,),
            )

        snapshots = []
        for r in rows:
            d = dict(r)
            try:
                d["context_config"] = json.loads(d["context_config"])
            except Exception:
                pass
            snapshots.append(d)

    return {"novel_id": novel_id, "snapshots": snapshots}


# ============================================================================
# BE-CTX-01: 章节上下文 GET/PUT API — 四层上下文 + 配置干预
# ============================================================================


@router.get("/{novel_id}/chapter/{chapter_num}/context")
async def api_get_chapter_context(novel_id: str, chapter_num: int) -> dict[str, Any]:
    """BE-CTX-01: 获取章节上下文 — 四层上下文 + 角色 + 规则 + 维度 + 完整 Prompt + 配置

    返回结构：
    {
        t0_hard, t1_triggered, t2_categorical, t3_dynamic,  # 四层上下文
        characters, rules, dimensions,                       # 附加信息
        full_prompt,                                         # 拼接的完整 Prompt
        config                                               # chapter_context_config 表配置
    }
    """
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        # 验证 novel 存在 + 加载 novel 信息
        novel_rows = await db.execute_fetchall(
            "SELECT id, title, subculture_package_id, taboos, style_convention, "
            "characters, world_info FROM novels WHERE id = ?",
            (novel_id,),
        )
        if not novel_rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

        novel = dict(novel_rows[0])
        package_id = novel.get("subculture_package_id", "")

        # 加载章节信息
        ch_rows = await db.execute_fetchall(
            "SELECT number, title, scene_description, characters_in_scene "
            "FROM chapters WHERE novel_id = ? AND number = ?",
            (novel_id, chapter_num),
        )
        chapter = dict(ch_rows[0]) if ch_rows else None

        # 加载上下文配置
        config_rows = await db.execute_fetchall(
            "SELECT locked_items, weight_overrides, removed_items, injected_rules, edited_items "
            "FROM chapter_context_config WHERE novel_id = ? AND chapter_num = ?",
            (novel_id, chapter_num),
        )
        config: dict[str, Any] = {
            "locked_items": [],
            "weight_overrides": {},
            "removed_items": [],
            "injected_rules": [],
            "edited_items": {},
        }
        if config_rows:
            c = dict(config_rows[0])
            config = {
                "locked_items": json.loads(c.get("locked_items") or "[]"),
                "weight_overrides": json.loads(c.get("weight_overrides") or "{}"),
                "removed_items": json.loads(c.get("removed_items") or "[]"),
                "injected_rules": json.loads(c.get("injected_rules") or "[]"),
                "edited_items": json.loads(c.get("edited_items") or "{}"),
            }

    # 构建四层上下文
    characters_in_scene: list[str] = []
    scene_description = ""
    if chapter:
        try:
            characters_in_scene = json.loads(chapter.get("characters_in_scene") or "[]")
        except (json.JSONDecodeError, TypeError):
            characters_in_scene = []
        scene_description = chapter.get("scene_description") or ""

    bundle = await build_context(
        novel_id=novel_id,
        package_id=package_id,
        chapter_num=chapter_num,
        characters=characters_in_scene,
        scene_description=scene_description,
    )

    # 附加信息：角色列表
    novel_characters = []
    try:
        novel_characters = json.loads(novel.get("characters") or "[]")
    except (json.JSONDecodeError, TypeError):
        pass

    # 附加信息：规则（taboos + injected_rules）
    rules: list[str] = []
    try:
        rules = json.loads(novel.get("taboos") or "[]")
    except (json.JSONDecodeError, TypeError):
        pass
    rules.extend(config.get("injected_rules", []))

    # 附加信息：维度（world_info 的分类键）
    dimensions: list[str] = []
    try:
        world_info = json.loads(novel.get("world_info") or "{}")
        dimensions = list(world_info.keys()) if isinstance(world_info, dict) else []
    except (json.JSONDecodeError, TypeError):
        pass

    # 拼接完整 Prompt
    prompt_parts: list[str] = []
    if bundle["t0_hard"]:
        prompt_parts.append("## 硬约束\n" + "\n".join(f"- {x}" for x in bundle["t0_hard"]))
    if bundle["t1_triggered"]:
        prompt_parts.append("## 触发角色\n" + "\n".join(bundle["t1_triggered"]))
    if bundle["t2_categorical"]:
        prompt_parts.append("## 语义检索\n" + "\n".join(bundle["t2_categorical"]))
    if bundle["t3_dynamic"]:
        prompt_parts.append("## 本章伏笔\n" + "\n".join(bundle["t3_dynamic"]))
    full_prompt = "\n\n".join(prompt_parts)

    return {
        "t0_hard": bundle["t0_hard"],
        "t1_triggered": bundle["t1_triggered"],
        "t2_categorical": bundle["t2_categorical"],
        "t3_dynamic": bundle["t3_dynamic"],
        "characters": novel_characters,
        "rules": rules,
        "dimensions": dimensions,
        "full_prompt": full_prompt,
        "config": config,
    }


@router.put("/{novel_id}/chapter/{chapter_num}/context")
async def api_put_chapter_context_v2(novel_id: str, chapter_num: int, req: ChapterContextConfigRequest) -> dict[str, Any]:
    """BE-CTX-01: 更新章节上下文配置 — UPSERT 到 chapter_context_config 表

    存储五种干预手段：locked_items / weight_overrides / removed_items / injected_rules / edited_items
    """
    import aiosqlite, uuid
    from database import get_db
    now = datetime.now(timezone.utc).isoformat()

    async with get_db() as db:
        # 验证 novel 存在
        novel_rows = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not novel_rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

        # UPSERT 配置
        existing = await db.execute_fetchall(
            "SELECT id FROM chapter_context_config WHERE novel_id = ? AND chapter_num = ?",
            (novel_id, chapter_num),
        )

        locked_json = json.dumps(req.locked_items, ensure_ascii=False)
        weight_json = json.dumps(req.weight_overrides, ensure_ascii=False)
        removed_json = json.dumps(req.removed_items, ensure_ascii=False)
        injected_json = json.dumps(req.injected_rules, ensure_ascii=False)
        edited_json = json.dumps(req.edited_items, ensure_ascii=False)

        if existing:
            await db.execute(
                "UPDATE chapter_context_config SET locked_items = ?, weight_overrides = ?, "
                "removed_items = ?, injected_rules = ?, edited_items = ?, updated_at = ? "
                "WHERE id = ?",
                (locked_json, weight_json, removed_json, injected_json, edited_json,
                 now, existing[0]["id"]),
            )
        else:
            config_id = uuid.uuid4().hex[:12]
            await db.execute(
                "INSERT INTO chapter_context_config "
                "(id, novel_id, chapter_num, locked_items, weight_overrides, "
                "removed_items, injected_rules, edited_items, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (config_id, novel_id, chapter_num, locked_json, weight_json,
                 removed_json, injected_json, edited_json, now, now),
            )
        await db.commit()

    return {
        "success": True,
        "novel_id": novel_id,
        "chapter_num": chapter_num,
        "config": {
            "locked_items": req.locked_items,
            "weight_overrides": req.weight_overrides,
            "removed_items": req.removed_items,
            "injected_rules": req.injected_rules,
            "edited_items": req.edited_items,
        },
    }


# ============================================================================
# BE-CTX-02: 上下文快照 POST (novel级) — 保存 novel 级快照
# ============================================================================


@router.post("/{novel_id}/context/snapshots")
async def api_create_novel_snapshot(novel_id: str, req: NovelSnapshotRequest) -> dict[str, Any]:
    """BE-CTX-02: 保存 novel 级上下文快照

    与章节级 POST /chapter/{n}/context/snapshot 不同，此端点接受任意 snapshot_data。
    存储到 context_snapshots 表，label 存 name，context_config 存 snapshot_data。
    """
    import aiosqlite, uuid
    from database import get_db
    now = datetime.now(timezone.utc).isoformat()

    async with get_db() as db:
        # 验证 novel 存在
        novel_rows = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not novel_rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

        snap_id = uuid.uuid4().hex
        snapshot_json = json.dumps(req.snapshot_data, ensure_ascii=False)

        await db.execute(
            "INSERT INTO context_snapshots (id, novel_id, chapter_num, label, "
            "context_config, prompt_preview, created_at) "
            "VALUES (?, ?, ?, ?, ?, NULL, ?)",
            (snap_id, novel_id, req.chapter_num, req.name, snapshot_json, now),
        )
        await db.commit()

    return {
        "success": True,
        "snapshot_id": snap_id,
        "name": req.name,
        "created_at": now,
    }
