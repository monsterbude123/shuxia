"""写作引擎 API — 聊天日志 + 审计端点"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from .writing_models import (
    RhythmRequest,
    RippleRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])


# ============================================================================
# Chat Log 查询（分页 + 会话列表）
# ============================================================================


@router.get("/{novel_id}/chat-logs")
async def api_chat_logs(
    novel_id: str,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页条数"),
    session_id: str = Query("", description="可选按会话筛选"),
) -> dict[str, Any]:
    """返回该 novel 的 AI 对话日志，支持分页和按会话筛选"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        offset = (page - 1) * page_size
        if session_id:
            total_row = await db.execute_fetchall(
                "SELECT COUNT(*) AS cnt FROM chat_logs WHERE novel_id = ? AND session_id = ?",
                (novel_id, session_id),
            )
            rows = await db.execute_fetchall(
                "SELECT id, novel_id, session_id, role, content, node_name, created_at "
                "FROM chat_logs WHERE novel_id = ? AND session_id = ? "
                "ORDER BY created_at ASC LIMIT ? OFFSET ?",
                (novel_id, session_id, page_size, offset),
            )
        else:
            total_row = await db.execute_fetchall(
                "SELECT COUNT(*) AS cnt FROM chat_logs WHERE novel_id = ?",
                (novel_id,),
            )
            rows = await db.execute_fetchall(
                "SELECT id, novel_id, session_id, role, content, node_name, created_at "
                "FROM chat_logs WHERE novel_id = ? "
                "ORDER BY created_at ASC LIMIT ? OFFSET ?",
                (novel_id, page_size, offset),
            )
        total = total_row[0]["cnt"] if total_row else 0
    return {
        "novel_id": novel_id,
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [dict(r) for r in rows],
    }


@router.get("/{novel_id}/chat-logs/sessions")
async def api_chat_logs_sessions(novel_id: str) -> dict[str, Any]:
    """列出该 novel 的所有会话 ID"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT DISTINCT session_id, COUNT(*) AS msg_count, "
            "MIN(created_at) AS started_at, MAX(created_at) AS last_at "
            "FROM chat_logs WHERE novel_id = ? "
            "GROUP BY session_id ORDER BY started_at DESC",
            (novel_id,),
        )
    return {
        "novel_id": novel_id,
        "sessions": [dict(r) for r in rows],
    }


# ============================================================================
# v0.5: Audit 端点 — 对应 GlobalAuditView 5 个 Tab
# ============================================================================


@router.post("/{novel_id}/audit/foreshadows")
async def api_audit_foreshadows(novel_id: str) -> dict[str, Any]:
    """伏笔审计：总数、回收率、状态、明细"""
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id, description, planted_chapter, trigger_chapter, resolved_chapter, status "
            "FROM foreshadows WHERE novel_id = ? ORDER BY planted_chapter",
            (novel_id,))
    total = len(rows)
    resolved = sum(1 for r in rows if r["status"] == "resolved")
    triggered = sum(1 for r in rows if r["status"] == "triggered")
    planted = sum(1 for r in rows if r["status"] == "planted")
    recovery_rate = round(resolved / total * 100, 1) if total else 100
    status_label = (
        "健康" if recovery_rate >= 90
        else "⚠ 关注" if recovery_rate >= 70
        else "❌ 需修复"
    )
    details = [
        {
            "id": r["id"],
            "description": r["description"][:80],
            "planted": r["planted_chapter"],
            "trigger": r["trigger_chapter"],
            "resolved": r["resolved_chapter"],
            "status": r["status"],
        }
        for r in rows
    ]
    return {
        "total": total, "resolved": resolved, "triggered": triggered,
        "planted": planted, "recovery_rate": recovery_rate,
        "status": status_label, "details": details,
    }


@router.post("/{novel_id}/audit/rhythm")
async def api_audit_rhythm(novel_id: str, req: RhythmRequest = RhythmRequest()) -> dict[str, Any]:
    """节奏热力图：每章的 pacing 数据"""
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        ch_rows = await db.execute_fetchall(
            "SELECT id, number, title FROM chapters WHERE novel_id = ? ORDER BY number",
            (novel_id,))
        rhythm = []
        for ch in ch_rows:
            beat_row = await db.execute_fetchall(
                "SELECT beats FROM beat_sheets WHERE chapter_id = ?", (ch["id"],))
            beats_data = json.loads(beat_row[0]["beats"]) if beat_row else {}
            beats = beats_data.get("beats", []) if isinstance(beats_data, dict) else (beats_data if isinstance(beats_data, list) else [])
            density = min(100, max(10, len(beats) * 15 + 30))
            pacing = (
                80 if any(b.get("type") in ("climax", "turning_point") for b in beats)
                else 50 if any(b.get("type") in ("development", "foreshadow") for b in beats)
                else 30
            )
            rhythm.append({
                "chapter": ch["number"],
                "title": ch["title"] or f"第{ch['number']}章",
                "density": density,
                "pacing": pacing,
                "beat_count": len(beats),
            })
    return {"rhythm": rhythm, "total_chapters": len(rhythm)}


@router.post("/{novel_id}/audit/ripple")
async def api_audit_ripple(novel_id: str, req: RippleRequest = RippleRequest()) -> dict[str, Any]:
    """涟漪传播分析"""
    import aiosqlite, json
    from database import get_db
    concept = req.changed_concept.strip()
    async with get_db() as db:
        # 搜索章节和世界信息中提及该概念的位置
        ch_rows = await db.execute_fetchall(
            "SELECT number, scene_description FROM chapters WHERE novel_id = ? ORDER BY number",
            (novel_id,))
        novel_row = await db.execute_fetchall(
            "SELECT world_info FROM novels WHERE id = ?", (novel_id,))
        world_info = json.loads(novel_row[0]["world_info"] or "{}") if novel_row else {}

    affected_chapters = []
    for ch in ch_rows:
        if concept and concept.lower() in (ch["scene_description"] or "").lower():
            affected_chapters.append(ch["number"])

    world_affected = []
    for cat, items in world_info.items():
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and concept.lower() in str(item).lower():
                    world_affected.append(item.get("title", cat))

    hops: list[dict] = []
    if affected_chapters:
        hops.append({"hop": 1, "nodes": [f"第{c}章" for c in affected_chapters[:10]], "impact": "直接引用"})
    if world_affected:
        hops.append({"hop": 2, "nodes": world_affected[:10], "impact": "设定关联"})

    total = len(affected_chapters) + len(world_affected)
    severity = min(5, max(1, total // 2 + 1))
    severity_labels = {1: "极低", 2: "低", 3: "中", 4: "高", 5: "极高"}
    return {
        "changed": concept or "(未指定)",
        "total_affected": total,
        "max_hops": len(hops),
        "severity": severity,
        "severity_label": severity_labels.get(severity, "未知"),
        "hops": hops,
    }


@router.post("/{novel_id}/audit/constitution")
async def api_audit_constitution(novel_id: str) -> dict[str, Any]:
    """宪法公理审计：检查章节是否违反 taboos"""
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        novel_row = await db.execute_fetchall(
            "SELECT taboos, style_convention FROM novels WHERE id = ?", (novel_id,))
        if not novel_row:
            raise HTTPException(404, "Novel not found")
        taboos = json.loads(novel_row[0]["taboos"] or "[]")
        ch_rows = await db.execute_fetchall(
            "SELECT number, title, scene_description, characters_in_scene FROM chapters WHERE novel_id = ? ORDER BY number",
            (novel_id,))

    axiom_checks: dict[str, dict] = {}
    for i, taboo in enumerate(taboos):
        t = taboo if isinstance(taboo, str) else taboo.get("statement", str(taboo))
        axiom_checks[f"公理{i+1}"] = {
            "statement": t[:100],
            "passed": True,
            "violations": 0,
        }

    violations_by_severity: dict[str, list] = {"high": [], "medium": [], "low": []}
    total_violations = 0
    for ch in ch_rows:
        desc = (ch["scene_description"] or "").lower()
        for i, taboo in enumerate(taboos):
            t = taboo if isinstance(taboo, str) else taboo.get("statement", str(taboo))
            keywords = [w.lower() for w in t.split() if len(w) >= 2]
            matches = [kw for kw in keywords if kw in desc]
            if len(matches) >= 2:
                total_violations += 1
                key = f"公理{i+1}"
                if key in axiom_checks:
                    axiom_checks[key]["passed"] = False
                    axiom_checks[key]["violations"] += 1
                violations_by_severity["low"].append({
                    "chapter": ch["number"],
                    "axiom": key,
                    "excerpt": desc[:80],
                })

    return {
        "total_chapters": len(ch_rows),
        "total_violations": total_violations,
        "axiom_checks": axiom_checks,
        "by_severity": violations_by_severity,
        "status": "全部通过" if total_violations == 0 else f"{total_violations} 处违例",
    }


@router.post("/{novel_id}/audit/creative")
async def api_audit_creative(novel_id: str) -> dict[str, Any]:
    """创作质量分析：风格一致性 + 角色出场 + 主题热度"""
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        novel_row = await db.execute_fetchall(
            "SELECT style_convention, world_info FROM novels WHERE id = ?", (novel_id,))
        style = json.loads(novel_row[0]["style_convention"] or "{}") if novel_row else {}
        ch_rows = await db.execute_fetchall(
            "SELECT number, characters_in_scene, scene_description FROM chapters WHERE novel_id = ? ORDER BY number",
            (novel_id,))

    character_appearances: dict[str, int] = {}
    for ch in ch_rows:
        chars = json.loads(ch["characters_in_scene"] or "[]")
        for c in chars:
            character_appearances[c] = character_appearances.get(c, 0) + 1

    theme_keywords = ["灵子", "L场", "绝灵", "万象宗", "神识", "灵压", "灵能"]
    theme_heatmap = []
    for ch in ch_rows:
        desc = (ch["scene_description"] or "").lower()
        score = sum(1 for kw in theme_keywords if kw.lower() in desc)
        theme_heatmap.append({
            "chapter": ch["number"],
            "theme_signals": min(10, score * 2),
            "density": min(1.0, score / 5),
        })

    return {
        "style_consistency": {
            "note": style.get("style", "冷峻写实"),
            "style_marker_count": len(style),
        },
        "character_appearances": character_appearances,
        "theme_heatmap": theme_heatmap,
        "global_suggestions": [
            f"已统计 {len(character_appearances)} 个角色的出场分布",
            f"主题信号覆盖 {sum(1 for t in theme_heatmap if t['theme_signals'] > 0)}/{len(theme_heatmap)} 章",
        ],
    }
