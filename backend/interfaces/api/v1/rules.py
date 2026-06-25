"""Rule CRUD API — 规则分层管理（Global / Project / File / Inline）"""
import uuid
import logging
from datetime import datetime

import aiosqlite
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from database import get_db
logger = logging.getLogger("shuxia.rules_api")
router = APIRouter(prefix="/api/v1/settings/rules", tags=["Rules"])


# ═══════════════════════════════════════════
# 请求/响应模型
# ═══════════════════════════════════════════

class RuleCreate(BaseModel):
    scope: str = "project"       # global | project | file | inline
    novel_id: str | None = None  # NULL for global
    file_path: str | None = None # file-scoped
    priority: int = 100
    label: str
    content: str
    enabled: bool = True


class RuleUpdate(BaseModel):
    scope: str | None = None
    novel_id: str | None = None
    file_path: str | None = None
    priority: int | None = None
    label: str | None = None
    content: str | None = None
    enabled: bool | None = None


class RuleResponse(BaseModel):
    id: str
    scope: str
    novel_id: str | None
    file_path: str | None
    priority: int
    label: str
    content: str
    enabled: bool
    created_at: str
    updated_at: str


# ═══════════════════════════════════════════
# 辅助函数
# ═══════════════════════════════════════════

def _row_to_rule(row: aiosqlite.Row) -> dict:
    result = dict(row)
    result["enabled"] = bool(result.get("enabled", 1))
    return result


# ═══════════════════════════════════════════
# GET /api/v1/settings/rules — 列表
# ═══════════════════════════════════════════

@router.get("", response_model=list[RuleResponse])
async def list_rules(
    novel_id: str | None = Query(None),
    scope: str | None = Query(None),
):
    async with get_db() as db:
        sql = "SELECT * FROM rules WHERE 1=1"
        params: list = []

        if novel_id is not None:
            sql += " AND novel_id = ?"
            params.append(novel_id)
        if scope is not None:
            sql += " AND scope = ?"
            params.append(scope)

        sql += " ORDER BY scope, priority, label"
        rows = await db.execute_fetchall(sql, params)
        rules = [_row_to_rule(r) for r in rows]
    return rules


# ═══════════════════════════════════════════
# POST /api/v1/settings/rules — 创建
# ═══════════════════════════════════════════

@router.post("", response_model=RuleResponse, status_code=201)
async def create_rule(req: RuleCreate):
    # 校验：非 global scope 必须提供 novel_id
    if req.scope != "global" and not req.novel_id:
        raise HTTPException(400, f"scope='{req.scope}' 时 novel_id 不能为空")

    rule_id = uuid.uuid4().hex[:12]
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    async with get_db() as db:
        try:
            await db.execute(
                """INSERT INTO rules
                   (id, scope, novel_id, file_path, priority, label, content, enabled, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    rule_id, req.scope, req.novel_id, req.file_path,
                    req.priority, req.label, req.content,
                    int(req.enabled), now, now,
                ),
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            raise HTTPException(400, f"Rule '{req.label}' 创建失败（数据冲突）")

        rows = await db.execute_fetchall(
            "SELECT * FROM rules WHERE id = ?", (rule_id,)
        )
        if not rows:
            raise HTTPException(500, "创建后查询失败")
        rule = _row_to_rule(rows[0])

    return rule


# ═══════════════════════════════════════════
# PUT /api/v1/settings/rules/{id} — 更新
# ═══════════════════════════════════════════

@router.put("/{rule_id}", response_model=RuleResponse)
async def update_rule(rule_id: str, req: RuleUpdate):
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM rules WHERE id = ?", (rule_id,)
        )
        if not rows:
            raise HTTPException(404, f"Rule '{rule_id}' 不存在")

        existing = rows[0]

    set_clauses = []
    params: list = []

    for field in ("scope", "novel_id", "file_path", "priority", "label", "content"):
        val = getattr(req, field)
        if val is not None:
            set_clauses.append(f"{field} = ?")
            params.append(val)

    if req.enabled is not None:
        set_clauses.append("enabled = ?")
        params.append(int(req.enabled))

    if not set_clauses:
        raise HTTPException(400, "没有可更新的字段")

    set_clauses.append("updated_at = ?")
    params.append(now)
    params.append(rule_id)

    # 校验 scope 变更后的一致性
    new_scope = req.scope if req.scope is not None else existing["scope"]
    new_novel_id = req.novel_id if req.novel_id is not None else existing["novel_id"]
    if new_scope != "global" and not new_novel_id:
        raise HTTPException(400, f"scope='{new_scope}' 时 novel_id 不能为空")

    async with get_db() as db:
        try:
            await db.execute(
                f"UPDATE rules SET {', '.join(set_clauses)} WHERE id = ?",
                params,
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            raise HTTPException(400, f"规则更新失败（数据冲突）")

        rows = await db.execute_fetchall(
            "SELECT * FROM rules WHERE id = ?", (rule_id,)
        )
        rule = _row_to_rule(rows[0])

    return rule


# ═══════════════════════════════════════════
# DELETE /api/v1/settings/rules/{id} — 删除
# ═══════════════════════════════════════════

@router.delete("/{rule_id}")
async def delete_rule(rule_id: str):
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM rules WHERE id = ?", (rule_id,)
        )
        if not rows:
            raise HTTPException(404, f"Rule '{rule_id}' 不存在")

        rule = _row_to_rule(rows[0])
        if rule["scope"] == "global":
            raise HTTPException(403, "Global scope 规则不可删除")

        # 清理关联的 agent_rules
        await db.execute(
            "DELETE FROM agent_rules WHERE rule_id = ?", (rule_id,)
        )
        await db.execute(
            "DELETE FROM rules WHERE id = ?", (rule_id,)
        )
        await db.commit()

    return {"deleted": rule_id}
