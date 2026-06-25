"""BE-FILE-01~03: 文件树服务 — 归档式文件组织

能力：
1. get_file_tree: 查询整棵树并组装为嵌套结构
2. create_node: 新建文件/文件夹节点
3. update_node: 更新节点属性
4. delete_node: 删除节点（级联删除子节点）
5. move_node: 移动节点到新父节点

设计原则：
- 独立服务模块，不依赖 writing.py
- 树状结构在 Python 层组装（避免递归 SQL）
- 所有节点带 children 数组，文件节点 children 为空
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import aiosqlite

from database import get_db
logger = logging.getLogger("shuxia.file_tree_service")


# ============================================================================
# 数据模型
# ============================================================================


VALID_TYPES = {"file", "folder"}
VALID_FOLDER_TYPES = {"normal", "stage", "category", "dimension", "smart"}
VALID_STATUSES = {"drafting", "completed", "reviewing"}


# ============================================================================
# 树组装
# ============================================================================


def _row_to_node(row: dict) -> dict[str, Any]:
    """将 DB 行转换为 API 响应节点（解析 JSON 字段）"""
    node = {
        "id": row["id"],
        "novel_id": row["novel_id"],
        "parent_id": row["parent_id"],
        "name": row["name"],
        "type": row["type"],
        "folder_type": row.get("folder_type", "normal"),
        "file_ref": row.get("file_ref"),
        "tags": json.loads(row.get("tags") or "[]"),
        "status": row.get("status", "drafting"),
        "sort_order": row.get("sort_order", 0),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
        "children": [],
    }
    return node


def _build_tree(nodes: list[dict]) -> list[dict[str, Any]]:
    """将扁平节点列表组装为树状结构

    算法：O(n) 单次遍历建索引 + O(n) 单次遍历挂载子节点
    """
    node_map: dict[str, dict] = {n["id"]: n for n in nodes}
    roots: list[dict] = []
    for n in nodes:
        parent_id = n["parent_id"]
        if parent_id and parent_id in node_map:
            node_map[parent_id]["children"].append(n)
        else:
            roots.append(n)
    # 按 sort_order 排序
    for n in nodes:
        n["children"].sort(key=lambda c: c.get("sort_order", 0))
    roots.sort(key=lambda r: r.get("sort_order", 0))
    return roots


# ============================================================================
# 公共 API
# ============================================================================


async def get_file_tree(novel_id: str) -> list[dict[str, Any]]:
    """获取 Novel 的完整文件树（嵌套结构）

    Args:
        novel_id: 小说 ID

    Returns:
        树状 FileNode 列表（根节点数组，每个节点含 children）
    """
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id, novel_id, parent_id, name, type, folder_type, "
            "file_ref, tags, status, sort_order, created_at, updated_at "
            "FROM file_tree WHERE novel_id = ? ORDER BY sort_order, created_at",
            (novel_id,),
        )

    if not rows:
        return []

    nodes = [_row_to_node(dict(r)) for r in rows]
    return _build_tree(nodes)


async def create_node(
    novel_id: str,
    *,
    name: str,
    type: str,
    parent_id: str | None = None,
    folder_type: str = "normal",
    file_ref: str | None = None,
    tags: list[str] | None = None,
    status: str = "drafting",
    sort_order: int = 0,
) -> dict[str, Any]:
    """创建文件树节点

    Args:
        novel_id: 小说 ID
        name: 节点名称
        type: 'file' | 'folder'
        parent_id: 父节点 ID（None = 根节点）
        folder_type: 文件夹类型（type='folder' 时生效）
        file_ref: 关联文档 ID（type='file' 时生效）
        tags: 标签列表
        status: 状态
        sort_order: 排序序号

    Returns:
        创建的节点对象

    Raises:
        ValueError: 参数校验失败
        LookupError: novel 或 parent 不存在
    """
    if type not in VALID_TYPES:
        raise ValueError(f"type 必须是 {VALID_TYPES} 之一，得到 '{type}'")
    if type == "folder" and folder_type not in VALID_FOLDER_TYPES:
        raise ValueError(f"folder_type 必须是 {VALID_FOLDER_TYPES} 之一，得到 '{folder_type}'")
    if status not in VALID_STATUSES:
        raise ValueError(f"status 必须是 {VALID_STATUSES} 之一，得到 '{status}'")

    node_id = uuid.uuid4().hex[:12]
    tags_json = json.dumps(tags or [], ensure_ascii=False)

    async with get_db() as db:
        # 验证 novel 存在
        novel_rows = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not novel_rows:
            raise LookupError(f"Novel '{novel_id}' 不存在")

        # 验证 parent 存在（如果指定了）
        if parent_id:
            parent_rows = await db.execute_fetchall(
                "SELECT id, type FROM file_tree WHERE id = ? AND novel_id = ?",
                (parent_id, novel_id),
            )
            if not parent_rows:
                raise LookupError(f"父节点 '{parent_id}' 不存在")
            if parent_rows[0]["type"] != "folder":
                raise ValueError("父节点必须是 folder 类型")

        await db.execute(
            "INSERT INTO file_tree (id, novel_id, parent_id, name, type, "
            "folder_type, file_ref, tags, status, sort_order) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (node_id, novel_id, parent_id, name, type,
             folder_type if type == "folder" else "normal",
             file_ref, tags_json, status, sort_order),
        )
        await db.commit()

        # 读取创建的节点
        rows = await db.execute_fetchall(
            "SELECT id, novel_id, parent_id, name, type, folder_type, "
            "file_ref, tags, status, sort_order, created_at, updated_at "
            "FROM file_tree WHERE id = ?",
            (node_id,),
        )

    node = _row_to_node(dict(rows[0]))
    logger.info("创建文件树节点: id=%s, novel=%s, name=%s, type=%s", node_id, novel_id, name, type)
    return node


async def update_node(
    novel_id: str,
    node_id: str,
    *,
    name: str | None = None,
    folder_type: str | None = None,
    file_ref: str | None = None,
    tags: list[str] | None = None,
    status: str | None = None,
    sort_order: int | None = None,
) -> dict[str, Any]:
    """更新文件树节点属性

    Args:
        novel_id: 小说 ID
        node_id: 节点 ID
        name: 新名称（可选）
        folder_type: 新文件夹类型（可选）
        file_ref: 新关联文档（可选）
        tags: 新标签列表（可选）
        status: 新状态（可选）
        sort_order: 新排序序号（可选）

    Returns:
        更新后的节点对象

    Raises:
        LookupError: 节点不存在
        ValueError: 参数校验失败
    """
    if status is not None and status not in VALID_STATUSES:
        raise ValueError(f"status 必须是 {VALID_STATUSES} 之一，得到 '{status}'")
    if folder_type is not None and folder_type not in VALID_FOLDER_TYPES:
        raise ValueError(f"folder_type 必须是 {VALID_FOLDER_TYPES} 之一，得到 '{folder_type}'")

    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id FROM file_tree WHERE id = ? AND novel_id = ?",
            (node_id, novel_id),
        )
        if not rows:
            raise LookupError(f"节点 '{node_id}' 不存在")

        updates: dict[str, Any] = {}
        if name is not None:
            updates["name"] = name
        if folder_type is not None:
            updates["folder_type"] = folder_type
        if file_ref is not None:
            updates["file_ref"] = file_ref
        if tags is not None:
            updates["tags"] = json.dumps(tags, ensure_ascii=False)
        if status is not None:
            updates["status"] = status
        if sort_order is not None:
            updates["sort_order"] = sort_order

        if updates:
            updates["updated_at"] = "datetime('now')"
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [node_id]
            await db.execute(f"UPDATE file_tree SET {set_clause} WHERE id = ?", vals)
            await db.commit()

        # 读取更新后的节点
        rows = await db.execute_fetchall(
            "SELECT id, novel_id, parent_id, name, type, folder_type, "
            "file_ref, tags, status, sort_order, created_at, updated_at "
            "FROM file_tree WHERE id = ?",
            (node_id,),
        )

    return _row_to_node(dict(rows[0]))


async def delete_node(novel_id: str, node_id: str) -> None:
    """删除文件树节点（级联删除所有子孙节点）

    使用递归 CTE 查找所有后代，单次 DELETE 批量清除，不依赖 PRAGMA foreign_keys。

    Raises:
        LookupError: 节点不存在
    """
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id FROM file_tree WHERE id = ? AND novel_id = ?",
            (node_id, novel_id),
        )
        if not rows:
            raise LookupError(f"节点 '{node_id}' 不存在")

        # 递归 CTE 找出所有后代（含自身）并删除
        await db.execute(
            "WITH RECURSIVE descendants AS ("
            "  SELECT id FROM file_tree WHERE id = ?"
            "  UNION ALL"
            "  SELECT f.id FROM file_tree f JOIN descendants d ON f.parent_id = d.id"
            ") DELETE FROM file_tree WHERE id IN (SELECT id FROM descendants)",
            (node_id,),
        )
        await db.commit()

    logger.info("删除文件树节点(含子孙): id=%s, novel=%s", node_id, novel_id)


async def move_node(
    novel_id: str,
    node_id: str,
    *,
    parent_id: str | None,
) -> dict[str, Any]:
    """移动节点到新父节点（拖拽改归属）

    Args:
        novel_id: 小说 ID
        node_id: 要移动的节点 ID
        parent_id: 新父节点 ID（None = 移到根节点）

    Returns:
        更新后的节点对象

    Raises:
        LookupError: 节点或新父节点不存在
        ValueError: 不能将节点移到自身或其子节点下（会创建环）
    """
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id, parent_id FROM file_tree WHERE id = ? AND novel_id = ?",
            (node_id, novel_id),
        )
        if not rows:
            raise LookupError(f"节点 '{node_id}' 不存在")

        if parent_id:
            # 验证新父节点存在且是 folder
            parent_rows = await db.execute_fetchall(
                "SELECT id, type FROM file_tree WHERE id = ? AND novel_id = ?",
                (parent_id, novel_id),
            )
            if not parent_rows:
                raise LookupError(f"目标父节点 '{parent_id}' 不存在")
            if parent_rows[0]["type"] != "folder":
                raise ValueError("目标父节点必须是 folder 类型")

            # 防止将节点移到自身或其子节点下（环检测）
            if parent_id == node_id:
                raise ValueError("不能将节点移到自身下")
            if await _is_descendant(db, node_id, parent_id, novel_id):
                raise ValueError("不能将节点移到其子节点下（会创建环）")

        await db.execute(
            "UPDATE file_tree SET parent_id = ?, updated_at = datetime('now') WHERE id = ?",
            (parent_id, node_id),
        )
        await db.commit()

        # 读取更新后的节点
        rows = await db.execute_fetchall(
            "SELECT id, novel_id, parent_id, name, type, folder_type, "
            "file_ref, tags, status, sort_order, created_at, updated_at "
            "FROM file_tree WHERE id = ?",
            (node_id,),
        )

    logger.info("移动文件树节点: id=%s, new_parent=%s", node_id, parent_id)
    return _row_to_node(dict(rows[0]))


async def _is_descendant(db, ancestor_id: str, candidate_id: str, novel_id: str) -> bool:
    """检查 candidate_id 是否是 ancestor_id 的后代（递归向上查 parent_id）

    用于 move_node 的环检测：如果要把 node 移到 parent 下，
    而 parent 是 node 的后代，就会创建环。
    """
    current = candidate_id
    visited: set[str] = set()
    while current and current not in visited:
        visited.add(current)
        if current == ancestor_id:
            return True
        rows = await db.execute_fetchall(
            "SELECT parent_id FROM file_tree WHERE id = ? AND novel_id = ?",
            (current, novel_id),
        )
        if not rows or not rows[0]["parent_id"]:
            break
        current = rows[0]["parent_id"]
    return False
