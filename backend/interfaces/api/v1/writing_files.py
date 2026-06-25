"""写作引擎 API — 文件树路由"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException

from engine.file_tree_service import (
    get_file_tree,
    create_node as file_tree_create_node,
    update_node as file_tree_update_node,
    delete_node as file_tree_delete_node,
    move_node as file_tree_move_node,
)

from .writing_models import (
    FileNodeCreateRequest,
    FileNodeUpdateRequest,
    FileMoveRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])


# ============================================================================
# BE-FILE-01: 文件树 GET API
# ============================================================================


@router.get("/{novel_id}/files/tree")
async def api_get_file_tree(novel_id: str) -> dict[str, Any]:
    """BE-FILE-01: 获取文件树 — 返回嵌套树状结构

    返回 FileNode[] 树状 JSON，每个节点含 children 数组。
    """
    import aiosqlite
    from database import get_db
    # 验证 novel 存在
    async with get_db() as db:
        novel_rows = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not novel_rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

    tree = await get_file_tree(novel_id)
    return {"novel_id": novel_id, "tree": tree}


# ============================================================================
# BE-FILE-02: 文件树 CRUD API
# ============================================================================


@router.post("/{novel_id}/files")
async def api_create_file_node(novel_id: str, req: FileNodeCreateRequest) -> dict[str, Any]:
    """BE-FILE-02: 新建文件树节点"""
    try:
        node = await file_tree_create_node(
            novel_id,
            name=req.name,
            type=req.type,
            parent_id=req.parent_id,
            folder_type=req.folder_type,
            file_ref=req.file_ref,
            tags=req.tags,
            status=req.status,
            sort_order=req.sort_order,
        )
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return {"success": True, "id": node["id"], "node": node}


@router.put("/{novel_id}/files/{node_id}")
async def api_update_file_node(novel_id: str, node_id: str, req: FileNodeUpdateRequest) -> dict[str, Any]:
    """BE-FILE-02: 更新文件树节点"""
    try:
        node = await file_tree_update_node(
            novel_id,
            node_id,
            name=req.name,
            folder_type=req.folder_type,
            file_ref=req.file_ref,
            tags=req.tags,
            status=req.status,
            sort_order=req.sort_order,
        )
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return {"success": True, "node": node}


@router.delete("/{novel_id}/files/{node_id}")
async def api_delete_file_node(novel_id: str, node_id: str) -> dict[str, Any]:
    """BE-FILE-02: 删除文件树节点（级联删除子节点）"""
    try:
        await file_tree_delete_node(novel_id, node_id)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {"success": True, "id": node_id}


# ============================================================================
# BE-FILE-03: 文件移动 API
# ============================================================================


@router.post("/{novel_id}/files/{node_id}/move")
async def api_move_file_node(novel_id: str, node_id: str, req: FileMoveRequest) -> dict[str, Any]:
    """BE-FILE-03: 移动文件节点 — 拖拽改归属

    将节点移到新父节点下。支持移到根节点（parent_id=null）。
    防止环：不能将节点移到自身或其子节点下。
    """
    try:
        node = await file_tree_move_node(
            novel_id,
            node_id,
            parent_id=req.parent_id,
        )
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return {"success": True, "node": node}
