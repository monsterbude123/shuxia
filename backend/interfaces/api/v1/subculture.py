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

logger = logging.getLogger("shuxia.subculture_api")
router = APIRouter(prefix="/api/v1/subculture-library", tags=["Subculture Library"])

VALID_TYPES = {"terminology", "meme", "style", "reference", "preference"}

# 亚文化包文档分类 → 库类型映射（extract 用）
_CATEGORY_TO_TYPE: dict[str, str] = {
    "physics": "terminology",
    "technique": "terminology",
    "culture": "meme",
    "style": "style",
    "character": "reference",
    "faction": "reference",
    "geography": "reference",
    "economy": "reference",
    "meta": "preference",
}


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
    """
    package_id = req.package_id
    async with get_db() as db:
        # 验证包存在
        pkg_rows = await db.execute_fetchall(
            "SELECT id, name FROM packages WHERE id = ?", (package_id,)
        )
        if not pkg_rows:
            raise EntityNotFoundError("Package", package_id)
        pkg_name = pkg_rows[0]["name"]

        # 读取包文档，按分类聚合
        doc_rows = await db.execute_fetchall(
            "SELECT file, title, category, description, load_triggers, content "
            "FROM documents WHERE package_id = ? ORDER BY file",
            (package_id,),
        )

        # 读取已存在的该包库条目（用于幂等去重）
        existing_rows = await db.execute_fetchall(
            "SELECT name, type FROM subculture_library WHERE source_package_id = ?",
            (package_id,),
        )
        existing_keys = {(r["name"], r["type"]) for r in existing_rows}

    # 按分类分组文档
    cat_docs: dict[str, list[dict]] = {}
    for row in doc_rows:
        cat = row["category"] or "meta"
        cat_docs.setdefault(cat, []).append({
            "file": row["file"],
            "title": row["title"] or row["file"],
            "description": row["description"] or "",
            "load_triggers": json.loads(row["load_triggers"] or "[]"),
            "content": row["content"] or "",
        })

    extracted: list[dict] = []
    created_items: list[tuple] = []  # (id, type, name, content_json, tags_json, package_id)

    for cat, docs in cat_docs.items():
        lib_type = _CATEGORY_TO_TYPE.get(cat, "reference")
        lib_name = f"{pkg_name} · {cat}"

        # 幂等：已存在则跳过
        if (lib_name, lib_type) in existing_keys:
            extracted.append({
                "type": lib_type,
                "name": lib_name,
                "entries": len(docs),
                "skipped": True,
            })
            continue

        # 构建条目内容：每个文档一个 entry
        entries = []
        for d in docs:
            entry: dict[str, Any] = {
                "key": d["title"],
                "value": d["description"] or d["content"][:200],
                "tags": d["load_triggers"],
                "examples": [],
            }
            entries.append(entry)

        item_id = uuid.uuid4().hex[:12]
        content_json = json.dumps({"entries": entries}, ensure_ascii=False)
        tags_json = json.dumps([cat], ensure_ascii=False)
        created_items.append((item_id, lib_type, lib_name, content_json, tags_json, package_id))
        extracted.append({
            "type": lib_type,
            "name": lib_name,
            "entries": len(docs),
            "skipped": False,
        })

    # 批量写入
    if created_items:
        async with get_db() as db:
            await db.executemany(
                "INSERT INTO subculture_library (id, type, name, content, tags, source_package_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                created_items,
            )
            await db.commit()

    created_count = sum(1 for e in extracted if not e.get("skipped"))
    return {
        "package_id": package_id,
        "extracted": extracted,
        "created_count": created_count,
    }
