"""亚文化维度管理 API — CRUD"""
import logging
from typing import List, Optional
import aiosqlite

from fastapi import APIRouter, HTTPException

from database import get_db
from subculture.models.schemas import DimensionCreate, DimensionUpdate

logger = logging.getLogger("shuxia.dimensions")

router = APIRouter(prefix="/api/packages", tags=["亚文化维度"])


def _row_to_dimension(row) -> dict:
    return {
        "id": row["id"],
        "package_id": row["package_id"],
        "key": row["key"],
        "label": row["label"],
        "category": row["category"] or "",
        "description": row["description"] or "",
    }


@router.get("/{package_id}/dimensions")
async def list_dimensions(package_id: str):
    """列出某个 package 的所有维度"""
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM dimensions WHERE package_id = ? ORDER BY id", (package_id,)
        )
    return {"total": len(rows), "dimensions": [_row_to_dimension(r) for r in rows]}


@router.post("/{package_id}/dimensions", status_code=201)
async def create_dimension(package_id: str, req: DimensionCreate):
    """创建新维度"""
    async with get_db() as db:
        try:
            cursor = await db.execute(
                "INSERT INTO dimensions (package_id, key, label, category, description) "
                "VALUES (?, ?, ?, ?, ?)",
                (package_id, req.key, req.label, req.category, req.description),
            )
            await db.commit()
            row = await db.execute_fetchall(
                "SELECT * FROM dimensions WHERE id = ?", (cursor.lastrowid,)
            )
        except aiosqlite.IntegrityError:
            raise HTTPException(409, f"维度 '{req.key}' 已存在")
    return _row_to_dimension(row[0])


@router.put("/{package_id}/dimensions/{dim_id}")
async def update_dimension(package_id: str, dim_id: int, req: DimensionUpdate):
    """更新维度"""
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM dimensions WHERE id = ? AND package_id = ?", (dim_id, package_id)
        )
        if not rows:
            raise HTTPException(404, "维度不存在")

        fields, values = [], []
        for key, val in [
            ("key", req.key), ("label", req.label),
            ("category", req.category), ("description", req.description),
        ]:
            if val is not None:
                fields.append(f"{key} = ?")
                values.append(val)
        if not fields:
            return _row_to_dimension(rows[0])

        values.extend([dim_id, package_id])
        try:
            await db.execute(
                f"UPDATE dimensions SET {', '.join(fields)} WHERE id = ? AND package_id = ?",
                values,
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            raise HTTPException(409, f"维度 key 冲突")

        rows = await db.execute_fetchall(
            "SELECT * FROM dimensions WHERE id = ? AND package_id = ?", (dim_id, package_id)
        )
    return _row_to_dimension(rows[0])


@router.delete("/{package_id}/dimensions/{dim_id}", status_code=204)
async def delete_dimension(package_id: str, dim_id: int):
    """删除维度"""
    async with get_db() as db:
        cursor = await db.execute(
            "DELETE FROM dimensions WHERE id = ? AND package_id = ?", (dim_id, package_id)
        )
        await db.commit()
        if cursor.rowcount == 0:
            raise HTTPException(404, "维度不存在")
