"""Skill v2 CRUD API

提供 Skill 的完整 CRUD + prompt 预览（变量替换渲染）。
"""
import json
import uuid
import logging
from datetime import datetime, timezone

import aiosqlite
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger("shuxia.skills_api")
router = APIRouter(prefix="/api/v1/settings/skills", tags=["Skills"])


# ═══════════════════════════════════════════
# 数据模型
# ═══════════════════════════════════════════

class SkillCreate(BaseModel):
    name: str
    description: str = ""
    category: str = "custom"
    prompt_template: str
    variables: list[dict] = []
    tool_chain: list[dict] = []
    context_selector: dict = {}
    post_process: dict = {}
    trigger_conditions: list[dict] = []
    enabled: bool = True


class SkillUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None
    prompt_template: str | None = None
    variables: list[dict] | None = None
    tool_chain: list[dict] | None = None
    context_selector: dict | None = None
    post_process: dict | None = None
    trigger_conditions: list[dict] | None = None
    enabled: bool | None = None


class PreviewRequest(BaseModel):
    variables: dict = {}


class PreviewResponse(BaseModel):
    prompt: str


# ═══════════════════════════════════════════
# GET /api/settings/skills — 获取所有 Skill
# ═══════════════════════════════════════════

def _row_to_skill(row: aiosqlite.Row) -> dict:
    """将数据库行转为 Skill 字典，JSON 字段自动反序列化。"""
    json_fields = [
        "variables", "tool_chain", "context_selector",
        "post_process", "trigger_conditions",
    ]
    result = dict(row)
    for field in json_fields:
        try:
            result[field] = json.loads(result[field])
        except (json.JSONDecodeError, TypeError, KeyError):
            pass
    result["enabled"] = bool(result.get("enabled", 1))
    result["is_system"] = bool(result.get("is_system", 0))
    return result


@router.get("")
async def list_skills():
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM skills ORDER BY category, name"
        )
        skills = [_row_to_skill(r) for r in rows]
    return {"skills": skills}


# ═══════════════════════════════════════════
# POST /api/settings/skills — 创建 Skill
# ═══════════════════════════════════════════

@router.post("")
async def create_skill(req: SkillCreate):
    from database import get_db
    skill_id = uuid.uuid4().hex
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    json_fields = {
        "variables": json.dumps(req.variables, ensure_ascii=False),
        "tool_chain": json.dumps(req.tool_chain, ensure_ascii=False),
        "context_selector": json.dumps(req.context_selector, ensure_ascii=False),
        "post_process": json.dumps(req.post_process, ensure_ascii=False),
        "trigger_conditions": json.dumps(req.trigger_conditions, ensure_ascii=False),
    }

    async with get_db() as db:
        try:
            await db.execute(
                """INSERT INTO skills
                   (id, name, description, category, prompt_template,
                    variables, tool_chain, context_selector, post_process,
                    trigger_conditions, enabled, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    skill_id, req.name, req.description, req.category,
                    req.prompt_template,
                    json_fields["variables"], json_fields["tool_chain"],
                    json_fields["context_selector"], json_fields["post_process"],
                    json_fields["trigger_conditions"],
                    int(req.enabled), now, now,
                ),
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            raise HTTPException(400, f"Skill '{req.name}' 已存在")
        rows = await db.execute_fetchall(
            "SELECT * FROM skills WHERE id = ?", (skill_id,)
        )
        skill = _row_to_skill(rows[0])

    return skill


# ═══════════════════════════════════════════
# PUT /api/settings/skills/{skill_id} — 更新 Skill
# ═══════════════════════════════════════════

@router.put("/{skill_id}")
async def update_skill(skill_id: str, req: SkillUpdate):
    from database import get_db
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    # 先检查是否存在
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM skills WHERE id = ?", (skill_id,)
        )
        if not rows:
            raise HTTPException(404, f"Skill {skill_id} 不存在")

    # 构建更新字段
    set_clauses = []
    params: list = []

    for field in ("name", "description", "category", "prompt_template"):
        val = getattr(req, field)
        if val is not None:
            set_clauses.append(f"{field} = ?")
            params.append(val)

    for field in ("variables", "tool_chain", "trigger_conditions"):
        val = getattr(req, field)
        if val is not None:
            set_clauses.append(f"{field} = ?")
            params.append(json.dumps(val, ensure_ascii=False))

    for field in ("context_selector", "post_process"):
        val = getattr(req, field)
        if val is not None:
            set_clauses.append(f"{field} = ?")
            params.append(json.dumps(val, ensure_ascii=False))

    if req.enabled is not None:
        set_clauses.append("enabled = ?")
        params.append(int(req.enabled))

    if not set_clauses:
        raise HTTPException(400, "没有可更新的字段")

    set_clauses.append("updated_at = ?")
    params.append(now)
    params.append(skill_id)

    async with get_db() as db:
        try:
            await db.execute(
                f"UPDATE skills SET {', '.join(set_clauses)} WHERE id = ?",
                params,
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            raise HTTPException(400, "Skill 名称冲突")
        rows = await db.execute_fetchall(
            "SELECT * FROM skills WHERE id = ?", (skill_id,)
        )
        skill = _row_to_skill(rows[0])

    return skill


# ═══════════════════════════════════════════
# DELETE /api/settings/skills/{skill_id} — 删除 Skill
# ═══════════════════════════════════════════

@router.delete("/{skill_id}")
async def delete_skill(skill_id: str):
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM skills WHERE id = ?", (skill_id,)
        )
        if not rows:
            raise HTTPException(404, f"Skill {skill_id} 不存在")

        skill = _row_to_skill(rows[0])
        if skill["is_system"]:
            raise HTTPException(403, "系统 Skill 不可删除")

        # 先清理关联的 agent_skills
        await db.execute(
            "DELETE FROM agent_skills WHERE skill_id = ?", (skill_id,)
        )
        await db.execute(
            "DELETE FROM skills WHERE id = ?", (skill_id,)
        )
        await db.commit()

    return {"deleted": skill_id}


# ═══════════════════════════════════════════
# POST /api/settings/skills/{skill_id}/preview — 预览渲染后的 prompt
# ═══════════════════════════════════════════

@router.post("/{skill_id}/preview")
async def preview_skill(skill_id: str, req: PreviewRequest):
    """不调用 LLM，仅做变量替换渲染。"""
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM skills WHERE id = ?", (skill_id,)
        )
        if not rows:
            raise HTTPException(404, f"Skill {skill_id} 不存在")

        skill = _row_to_skill(rows[0])

    template = skill["prompt_template"]
    for var_name, var_value in req.variables.items():
        template = template.replace("{{" + var_name + "}}", str(var_value))

    return PreviewResponse(prompt=template)
