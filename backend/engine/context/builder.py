"""上下文构建器 — 四层洋葱模型（T0/T1/T2/T3）

供 chapter_writing_graph.context_node 和 BE-CTX-01 context API 共用。

四层定义（spec §4.1-F）：
- T0 硬约束：全局规则、不可违反（Novel.taboos + style_convention）
- T1 触发角色：本章出场角色档案（按角色名 LIKE 匹配）
- T2 语义检索：ChromaDB 向量检索相关片段（降级分类查询）
- T3 伏笔：本章 trigger/resolved 的伏笔列表
"""

from __future__ import annotations

import json
import logging
from typing import TypedDict

import aiosqlite

from database import get_db
from subculture.services.chroma_store import search as chroma_search

logger = logging.getLogger("shuxia.context_builder")


# ============================================================================
# 类型定义
# ============================================================================


class ContextBundle(TypedDict):
    """四层上下文打包结果。

    字段与 engine.graph.states.ContextLayers 一致，方便直接注入 WriterState。
    """
    t0_hard: list[str]         # T0 硬约束：全局规则、不可违反
    t1_triggered: list[str]    # T1 触发角色：本章出场角色档案
    t2_categorical: list[str]  # T2 语义检索：ChromaDB 向量检索相关片段
    t3_dynamic: list[str]      # T3 伏笔：未回收伏笔列表


# ============================================================================
# DB 工具（与 chapter_writing_nodes 原实现一致）
# ============================================================================


async def _db_fetchone(sql: str, params: tuple = ()) -> dict | None:
    async with get_db() as db:
        rows = await db.execute_fetchall(sql, params)
        if rows:
            return dict(rows[0])
    return None


async def _db_fetchall(sql: str, params: tuple = ()) -> list[dict]:
    async with get_db() as db:
        rows = await db.execute_fetchall(sql, params)
        return [dict(r) for r in rows]


# ============================================================================
# 四层构建
# ============================================================================


async def _build_t0(novel_id: str) -> list[str]:
    """T0 硬约束：Novel.taboos + style_convention（不检索，必加载）"""
    t0: list[str] = []
    novel = await _db_fetchone(
        "SELECT taboos, style_convention FROM novels WHERE id = ?", (novel_id,)
    )
    if not novel:
        return t0

    taboos_list = json.loads(novel["taboos"] or "[]")
    t0.extend(taboos_list)

    style = novel.get("style_convention", "{}")
    if style and style != "{}":
        t0.append(f"【文风公约】{style}")

    return t0


async def _build_t1(package_id: str, characters: list[str]) -> list[str]:
    """T1 触发角色：场景角色文档（按角色名 LIKE 匹配，按内容长度降序取 top3）"""
    t1: list[str] = []
    for char in characters:
        docs = await _db_fetchall(
            "SELECT title, content FROM documents "
            "WHERE package_id = ? AND (title LIKE ? OR title LIKE ?) "
            "ORDER BY LENGTH(content) DESC LIMIT 3",
            (package_id, f"%{char}%", f"%{char}%" if char else "%"),
        )
        for d in docs:
            t1.append(f"【{d['title']}】{d['content'][:500]}")
    return t1


async def _build_t2(package_id: str, scene_desc: str) -> list[str]:
    """T2 语义检索：ChromaDB 优先，降级分类查询"""
    t2: list[str] = []

    chroma_results: list[dict] = []
    if scene_desc:
        try:
            chroma_results = chroma_search(package_id, scene_desc, k=4)
        except Exception as e:
            logger.warning("ChromaDB T2 语义检索失败（降级分类查询）: %s", e)

    if chroma_results:
        for cr in sorted(chroma_results, key=lambda x: x.get("score", 1.0))[:4]:
            file_name = cr.get("file", "")
            doc = await _db_fetchone(
                "SELECT title, content FROM documents WHERE package_id = ? AND file = ?",
                (package_id, file_name),
            )
            if doc:
                t2.append(
                    f"【语义检索 score={cr.get('score', 0):.3f}】{doc['content'][:400]}"
                )
        return t2

    # 降级：按分类查询
    categories = ["physics", "faction", "technique", "geography"]
    for cat in categories:
        docs = await _db_fetchall(
            "SELECT title, content FROM documents "
            "WHERE package_id = ? AND category = ? "
            "LIMIT 2",
            (package_id, cat),
        )
        for d in docs:
            t2.append(f"【{cat}】{d['content'][:400]}")
    return t2


async def _build_t3(novel_id: str, chapter_num: int) -> list[str]:
    """T3 伏笔：本章 trigger/resolved 的伏笔"""
    t3: list[str] = []
    foreshadows = await _db_fetchall(
        "SELECT description FROM foreshadows "
        "WHERE novel_id = ? AND (trigger_chapter = ? OR resolved_chapter = ?)",
        (novel_id, chapter_num, chapter_num),
    )
    for f in foreshadows:
        t3.append(f"【本章伏笔】{f['description']}")
    return t3


# ============================================================================
# 公共入口
# ============================================================================


async def build_context(
    novel_id: str,
    package_id: str,
    chapter_num: int,
    characters: list[str],
    scene_description: str = "",
) -> ContextBundle:
    """构建四层上下文（T0/T1/T2/T3）。

    参数：
        novel_id: 小说 ID
        package_id: 亚文化包 ID
        chapter_num: 章号
        characters: 场景出场角色名列表
        scene_description: 当前章场景描述（驱动 T2 语义检索）

    返回：
        ContextBundle，字段与 WriterState.context_layers 兼容，可直接注入。
    """
    t0_hard = await _build_t0(novel_id)
    t1_triggered = await _build_t1(package_id, characters)
    t2_categorical = await _build_t2(package_id, scene_description)
    t3_dynamic = await _build_t3(novel_id, chapter_num)

    return ContextBundle(
        t0_hard=t0_hard,
        t1_triggered=t1_triggered,
        t2_categorical=t2_categorical,
        t3_dynamic=t3_dynamic,
    )
