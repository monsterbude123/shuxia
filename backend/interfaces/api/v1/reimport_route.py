# -*- coding: utf-8 -*-
"""Direct reimport route for workaround."""
from fastapi import APIRouter, HTTPException
import aiosqlite, json
from database import get_db
from engine.graph.subculture_importer import create_novel_with_subculture

router = APIRouter(prefix="/api/writing", tags=["写作引擎-直接路由"])

@router.post("/novels/{novel_id}/reimport")
async def api_reimport_novel(novel_id: str):
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT title, subculture_package_id FROM novels WHERE id = ?", (novel_id,)
        )
        if not row:
            raise HTTPException(status_code=404, detail="Novel not found")
        title = row[0]["title"]
        package_id = row[0]["subculture_package_id"]

    result = await create_novel_with_subculture(
        title=title, package_id=package_id, novel_id=novel_id,
    )
    return result
