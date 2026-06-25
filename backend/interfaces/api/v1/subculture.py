"""Subculture Library CRUD + Extract API

提供亚文化素材库的 CRUD 操作，以及从 Package 提取素材的端点。
亚文化库是独立资源域（术语/梗/风格/参考作品/圈层偏好），不是包管理的替代。
Spec v0.4.0 §4.3-J。
"""
import json
import logging
import uuid
from typing import Any

import aiosqlite
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from database import get_db
from exceptions.domain import EntityNotFoundError, ValidationError
from subculture.services.library_sync_service import extract_library_inner

logger = logging.getLogger("shuxia.subculture_api")
router = APIRouter(prefix="/api/v1/subculture-library", tags=["Subculture Library"])

# P2 新增 router：5 个新端点（design.md §3.3）
# 与 subculture-library 路由共存，前缀不同避免冲突
subculture_api_router = APIRouter(prefix="/api/v1/subculture", tags=["Subculture API v1"])

VALID_TYPES = {"terminology", "meme", "style", "reference", "preference"}


# ═══════════════════════════════════════════
# 请求/响应模型
# ═══════════════════════════════════════════

class LibraryItemCreate(BaseModel):
    model_config = {"extra": "forbid"}
    type: str
    name: str
    content: dict[str, Any] = Field(default_factory=lambda: {"entries": []})
    tags: list[str] = Field(default_factory=list)
    source_package_id: str | None = None


class LibraryItemUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    type: str | None = None
    name: str | None = None
    content: dict[str, Any] | None = None
    tags: list[str] | None = None


class ExtractRequest(BaseModel):
    model_config = {"extra": "forbid"}
    package_id: str


# ═══════════════════════════════════════════
# 辅助函数
# ═══════════════════════════════════════════

def _row_to_item(row: aiosqlite.Row) -> dict:
    return {
        "id": row["id"],
        "type": row["type"],
        "name": row["name"],
        "content": json.loads(row["content"] or '{"entries": []}'),
        "tags": json.loads(row["tags"] or "[]"),
        "source_package_id": row["source_package_id"],
        "source_doc_file": row["source_doc_file"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _validate_type(type_val: str) -> None:
    if type_val not in VALID_TYPES:
        raise ValidationError(
            f"无效的类型 '{type_val}'，可选: {', '.join(sorted(VALID_TYPES))}"
        )


# ═══════════════════════════════════════════
# GET /api/v1/subculture-library — 列表
# ═══════════════════════════════════════════

@router.get("")
async def list_library(
    type: str | None = Query(None, description="筛选类型"),
):
    if type is not None:
        _validate_type(type)
    async with get_db() as db:
        if type is not None:
            rows = await db.execute_fetchall(
                "SELECT * FROM subculture_library WHERE type = ? ORDER BY created_at DESC",
                (type,),
            )
        else:
            rows = await db.execute_fetchall(
                "SELECT * FROM subculture_library ORDER BY created_at DESC"
            )
    items = [_row_to_item(r) for r in rows]
    return {"items": items, "total": len(items)}


# ═══════════════════════════════════════════
# POST /api/v1/subculture-library — 创建
# ═══════════════════════════════════════════

@router.post("", status_code=201)
async def create_library_item(req: LibraryItemCreate):
    _validate_type(req.type)
    item_id = uuid.uuid4().hex[:12]
    content_json = json.dumps(req.content, ensure_ascii=False)
    tags_json = json.dumps(req.tags, ensure_ascii=False)
    async with get_db() as db:
        await db.execute(
            "INSERT INTO subculture_library (id, type, name, content, tags, source_package_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (item_id, req.type, req.name, content_json, tags_json, req.source_package_id),
        )
        await db.commit()
        rows = await db.execute_fetchall(
            "SELECT * FROM subculture_library WHERE id = ?", (item_id,)
        )
    return _row_to_item(rows[0])


# ═══════════════════════════════════════════
# GET /api/v1/subculture-library/{item_id} — 单个
# ═══════════════════════════════════════════

@router.get("/{item_id}")
async def get_library_item(item_id: str):
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM subculture_library WHERE id = ?", (item_id,)
        )
    if not rows:
        raise EntityNotFoundError("LibraryItem", item_id)
    return _row_to_item(rows[0])


# ═══════════════════════════════════════════
# PUT /api/v1/subculture-library/{item_id} — 更新
# ═══════════════════════════════════════════

@router.put("/{item_id}")
async def update_library_item(item_id: str, req: LibraryItemUpdate):
    if req.type is not None:
        _validate_type(req.type)

    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM subculture_library WHERE id = ?", (item_id,)
        )
        if not rows:
            raise EntityNotFoundError("LibraryItem", item_id)

        fields: list[str] = []
        values: list[Any] = []
        if req.type is not None:
            fields.append("type = ?")
            values.append(req.type)
        if req.name is not None:
            fields.append("name = ?")
            values.append(req.name)
        if req.content is not None:
            fields.append("content = ?")
            values.append(json.dumps(req.content, ensure_ascii=False))
        if req.tags is not None:
            fields.append("tags = ?")
            values.append(json.dumps(req.tags, ensure_ascii=False))

        if fields:
            fields.append("updated_at = datetime('now')")
            values.append(item_id)
            await db.execute(
                f"UPDATE subculture_library SET {', '.join(fields)} WHERE id = ?",
                values,
            )
            await db.commit()

        rows = await db.execute_fetchall(
            "SELECT * FROM subculture_library WHERE id = ?", (item_id,)
        )
    return _row_to_item(rows[0])


# ═══════════════════════════════════════════
# DELETE /api/v1/subculture-library/{item_id} — 删除
# ═══════════════════════════════════════════

@router.delete("/{item_id}", status_code=204)
async def delete_library_item(item_id: str):
    async with get_db() as db:
        cursor = await db.execute(
            "DELETE FROM subculture_library WHERE id = ?", (item_id,)
        )
        await db.commit()
    if cursor.rowcount == 0:
        raise EntityNotFoundError("LibraryItem", item_id)
    return None


# ═══════════════════════════════════════════
# POST /api/v1/subculture-library/extract — 从包提取
# ═══════════════════════════════════════════

@router.post("/extract")
async def extract_library(req: ExtractRequest):
    """从亚文化包提取高频片段（术语/梗/风格等）到库。

    按文档分类聚合，每个分类组生成一条库条目。
    已存在相同 (name, type, source_package_id) 的条目会跳过（幂等）。
    D2: 双层存储 source_doc_file（表级 + entry 级）。
    """
    package_id = req.package_id
    async with get_db() as db:
        try:
            result = await extract_library_inner(db, package_id)
        except ValueError as e:
            # 包不存在
            raise EntityNotFoundError("Package", package_id)
        await db.commit()

    return {
        "package_id": package_id,
        "extracted": result["extracted"],
        "created_count": result["created_count"],
    }


# ═══════════════════════════════════════════
# P2 新端点：/api/v1/subculture/...（design.md §3.3）
# ═══════════════════════════════════════════

@subculture_api_router.post("/extract/{package_id}")
async def extract_library_by_path(package_id: str):
    """POST /api/v1/subculture/extract/{package_id}

    路径参数形式 extract（design.md §3.3.1，spec import-extract-merge scenario 1）。
    与 POST /api/v1/subculture-library/extract（body 形式）功能一致，作为路径别名。
    """
    async with get_db() as db:
        try:
            result = await extract_library_inner(db, package_id)
        except ValueError:
            raise EntityNotFoundError("Package", package_id)
        await db.commit()

    return {
        "package_id": package_id,
        "extracted": result["extracted"],
        "created_count": result["created_count"],
    }


@subculture_api_router.get("/entries/{entry_id}/source")
async def get_entry_source(entry_id: str):
    """GET /api/v1/subculture/entries/{entry_id}/source

    返回 entry 的原文内容（spec subculture-source-tracing scenario 4-5）。
    - entry 不存在 → 404
    - entry 存在但 source_doc_file 为 NULL（手工条目）→ exists=false
    - entry 存在 + source_doc_file 非 NULL + documents 表有对应行 → exists=true, content
    - entry 存在 + source_doc_file 非 NULL + documents 表无对应行 → exists=false（原文已删）
    """
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id, source_doc_file, source_package_id "
            "FROM subculture_library WHERE id = ?",
            (entry_id,),
        )
        if not rows:
            raise EntityNotFoundError("Entry", entry_id)

        entry = rows[0]
        source_doc_file = entry["source_doc_file"]
        source_package_id = entry["source_package_id"]

        # 手工条目（source_doc_file IS NULL）→ exists=false
        if not source_doc_file:
            return {
                "entry_id": entry_id,
                "source_doc_file": None,
                "source_package_id": source_package_id,
                "content": None,
                "exists": False,
            }

        # 查 documents 表取原文
        doc_rows = await db.execute_fetchall(
            "SELECT content FROM documents "
            "WHERE package_id = ? AND file = ?",
            (source_package_id, source_doc_file),
        )
        if not doc_rows:
            # 原文已删除
            return {
                "entry_id": entry_id,
                "source_doc_file": source_doc_file,
                "source_package_id": source_package_id,
                "content": None,
                "exists": False,
            }

        return {
            "entry_id": entry_id,
            "source_doc_file": source_doc_file,
            "source_package_id": source_package_id,
            "content": doc_rows[0]["content"] or "",
            "exists": True,
        }


@subculture_api_router.get("/entries/{entry_id}/diff")
async def get_entry_diff(entry_id: str):
    """GET /api/v1/subculture/entries/{entry_id}/diff

    返回 entry 的解析对比数据（spec parse-diff-view scenario 1-3）。
    - entry 不存在 → 404
    - entry 存在 + 原文存在 → raw_markdown + parsed + referenced_count
    - entry 存在但 source_doc_file 为 NULL → raw_markdown=null, parsed 字段 null
    - 原文已删除 → raw_markdown=null, parsed 字段 null（spec scenario 3-4 "未解析"）

    parsed 字段来自 documents 表的 title/category/description/load_triggers。
    referenced_count = 以该 entry 的 source_doc_file 为源的库条目数（含自身）。
    """
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id, source_doc_file, source_package_id "
            "FROM subculture_library WHERE id = ?",
            (entry_id,),
        )
        if not rows:
            raise EntityNotFoundError("Entry", entry_id)

        entry = rows[0]
        source_doc_file = entry["source_doc_file"]
        source_package_id = entry["source_package_id"]

        # 手工条目（source_doc_file IS NULL）→ 全部 null/0
        if not source_doc_file:
            return {
                "entry_id": entry_id,
                "source_doc_file": None,
                "raw_markdown": None,
                "parsed": {
                    "title": None,
                    "category": None,
                    "description": None,
                    "load_triggers": [],
                },
                "referenced_count": 0,
            }

        # 查 documents 表取原文 + parsed 字段
        doc_rows = await db.execute_fetchall(
            "SELECT title, category, description, load_triggers, content "
            "FROM documents WHERE package_id = ? AND file = ?",
            (source_package_id, source_doc_file),
        )
        # 统计被引用次数（含自身）
        ref_rows = await db.execute_fetchall(
            "SELECT COUNT(*) as cnt FROM subculture_library "
            "WHERE source_doc_file = ?",
            (source_doc_file,),
        )
        referenced_count = ref_rows[0]["cnt"] if ref_rows else 0

        if not doc_rows:
            # 原文已删除 → raw_markdown/parsed 全 null，但 referenced_count 仍按 library 统计
            return {
                "entry_id": entry_id,
                "source_doc_file": source_doc_file,
                "raw_markdown": None,
                "parsed": {
                    "title": None,
                    "category": None,
                    "description": None,
                    "load_triggers": [],
                },
                "referenced_count": referenced_count,
            }

        doc = doc_rows[0]
        return {
            "entry_id": entry_id,
            "source_doc_file": source_doc_file,
            "raw_markdown": doc["content"] or "",
            "parsed": {
                "title": doc["title"] or None,
                "category": doc["category"] or None,
                "description": doc["description"] or None,
                "load_triggers": json.loads(doc["load_triggers"] or "[]"),
            },
            "referenced_count": referenced_count,
        }


@subculture_api_router.post("/packages/{package_id}/reparse")
async def reparse_package_alias(package_id: str):
    """POST /api/v1/subculture/packages/{package_id}/reparse

    路径别名（design.md §3.3.4，spec reparse-library-sync scenario 5）。
    与 P1 实现的 POST /api/packages/{id}/reparse 共用同一 handler，
    调用同一 library_sync_service 内核，响应含三计数。
    """
    # 委托给 packages_router 的 handler（已含 D3 同步事务 + 三计数）
    from subculture.routers.packages import api_reparse_package
    return await api_reparse_package(package_id)


@subculture_api_router.get("/library")
async def list_library_v1(
    package_id: str | None = Query(None, description="按 source_package_id 过滤"),
    source_doc_file: str | None = Query(None, description="按 source_doc_file 过滤（spec L1-050 scenario 6 反向跳转）"),
):
    """GET /api/v1/subculture/library

    库列表（含 source_doc_file，spec subculture-library-browse scenario 1）。
    支持 package_id + source_doc_file 组合过滤。
    """
    # 构造 WHERE 子句
    where_clauses = []
    params: list[Any] = []
    if package_id is not None:
        where_clauses.append("source_package_id = ?")
        params.append(package_id)
    if source_doc_file is not None:
        where_clauses.append("source_doc_file = ?")
        params.append(source_doc_file)

    where_sql = (" WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
    sql = f"SELECT * FROM subculture_library{where_sql} ORDER BY created_at DESC"

    async with get_db() as db:
        rows = await db.execute_fetchall(sql, params)
    items = [_row_to_item(r) for r in rows]
    return {"items": items, "total": len(items)}
