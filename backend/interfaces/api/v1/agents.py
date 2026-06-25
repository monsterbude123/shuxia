"""Agent CRUD API — 可配置的 AI 角色实体管理"""
import json
import uuid
import logging
from datetime import datetime

import aiosqlite
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from database import get_db
logger = logging.getLogger("shuxia.agents_api")
router = APIRouter(prefix="/api/v1/settings/agents", tags=["Agents"])

# ═══════════════════════════════════════════
# 请求/响应模型
# ═══════════════════════════════════════════


class AgentCreate(BaseModel):
    name: str
    persona: str
    context_config: dict
    default_model: str = "deepseek-v3"
    skill_ids: list[str] = []
    tool_names: list[str] = []
    rule_ids: list[str] = []


class AgentUpdate(BaseModel):
    name: str | None = None
    persona: str | None = None
    context_config: dict | None = None
    default_model: str | None = None
    skill_ids: list[str] | None = None
    tool_names: list[str] | None = None
    rule_ids: list[str] | None = None


class AgentResponse(BaseModel):
    id: str
    name: str
    persona: str
    context_config: dict
    default_model: str
    is_system: bool
    skill_ids: list[str]
    tool_names: list[str]
    rule_ids: list[str]
    created_at: str
    updated_at: str


class TestAgentRequest(BaseModel):
    instruction: str = "你好，请介绍一下你自己。"


# ═══════════════════════════════════════════
# 种子数据
# ═══════════════════════════════════════════

PRESET_AGENTS = [
    {
        "id": "chapter-reviewer",
        "name": "章节审查",
        "persona": "你是一名资深的章节审查员，专注于小说章节的内容质量审核。你严格但公正，能敏锐发现逻辑漏洞、角色行为不一致、世界观规则违反等问题。",
        "default_model": "deepseek-v3",
    },
    {
        "id": "dialogue-polisher",
        "name": "对话打磨",
        "persona": "你是一名专业的对话打磨师，擅长让角色的对白更自然、更有辨识度。你关注语气词、句式习惯、身份用词差异等细节，确保每个角色有独特的声音。",
        "default_model": "deepseek-v3",
    },
    {
        "id": "plot-designer",
        "name": "剧情设计",
        "persona": "你是一名经验丰富的剧情设计师，精通戏剧结构、节奏控制和冲突编排。你了解各种叙事手法，能帮作者规划章节节奏、埋设伏笔和安排高潮节点。",
        "default_model": "deepseek-v3",
    },
    {
        "id": "world-builder",
        "name": "世界观构建",
        "persona": "你是一名世界观构建师，专注于虚构世界的底层规则设计。你擅长设计物理法则、社会结构、势力关系、经济体系等，确保世界逻辑自洽且富有层次。",
        "default_model": "deepseek-v3",
    },
    {
        "id": "style-cop",
        "name": "风格审查",
        "persona": "你是一名严格的风格审查官，确保文本符合指定的文风规范。你关注句式长短、描写密度、视角一致性、用词风格等，不放过任何风格偏离。",
        "default_model": "deepseek-v3",
    },
]


async def seed_agents():
    """如果 agents 表为空，插入 5 个系统预设 Agent"""
    async with get_db() as db:
        count_row = await db.execute_fetchall("SELECT COUNT(*) AS cnt FROM agents")
        if count_row and count_row[0]["cnt"] > 0:
            return

        now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        for agent in PRESET_AGENTS:
            await db.execute(
                "INSERT OR IGNORE INTO agents (id, name, persona, context_config, default_model, is_system, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
                (
                    agent["id"],
                    agent["name"],
                    agent["persona"],
                    "{}",
                    agent["default_model"],
                    now,
                    now,
                ),
            )
        await db.commit()
        logger.info("种子数据已插入 %d 个系统 Agent", len(PRESET_AGENTS))


# ═══════════════════════════════════════════
# 辅助函数
# ═══════════════════════════════════════════


async def _fetch_associations(db: aiosqlite.Connection, agent_id: str) -> tuple[list[str], list[str], list[str]]:
    """查询关联的 skill_ids / tool_names / rule_ids"""
    skill_rows = await db.execute_fetchall(
        "SELECT skill_id FROM agent_skills WHERE agent_id = ? ORDER BY sort_order", (agent_id,)
    )
    skill_ids = [r["skill_id"] for r in skill_rows]

    tool_rows = await db.execute_fetchall(
        "SELECT tool_name FROM agent_tools WHERE agent_id = ?", (agent_id,)
    )
    tool_names = [r["tool_name"] for r in tool_rows]

    rule_rows = await db.execute_fetchall(
        "SELECT rule_id FROM agent_rules WHERE agent_id = ?", (agent_id,)
    )
    rule_ids = [r["rule_id"] for r in rule_rows]

    return skill_ids, tool_names, rule_ids


def _row_to_response(row: dict, skill_ids: list[str], tool_names: list[str], rule_ids: list[str]) -> AgentResponse:
    return AgentResponse(
        id=row["id"],
        name=row["name"],
        persona=row["persona"],
        context_config=json.loads(row["context_config"]) if isinstance(row["context_config"], str) else row["context_config"],
        default_model=row["default_model"],
        is_system=bool(row["is_system"]),
        skill_ids=skill_ids,
        tool_names=tool_names,
        rule_ids=rule_ids,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


# ═══════════════════════════════════════════
# GET /api/v1/settings/agents — 列表
# ═══════════════════════════════════════════

@router.get("", response_model=list[AgentResponse])
async def list_agents():
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT * FROM agents ORDER BY is_system DESC, name ASC")
        result = []
        for row in rows:
            skill_ids, tool_names, rule_ids = await _fetch_associations(db, row["id"])
            result.append(_row_to_response(row, skill_ids, tool_names, rule_ids))
    return result


# ═══════════════════════════════════════════
# POST /api/v1/settings/agents — 创建
# ═══════════════════════════════════════════

@router.post("", response_model=AgentResponse, status_code=201)
async def create_agent(req: AgentCreate):
    agent_id = uuid.uuid4().hex[:12]
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    context_config = json.dumps(req.context_config, ensure_ascii=False)

    async with get_db() as db:
        # 名称唯一性检查
        existing = await db.execute_fetchall("SELECT id FROM agents WHERE name = ?", (req.name,))
        if existing:
            raise HTTPException(409, f"Agent '{req.name}' 已存在")

        await db.execute("BEGIN")
        try:
            await db.execute(
                "INSERT INTO agents (id, name, persona, context_config, default_model, is_system, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, 0, ?, ?)",
                (agent_id, req.name, req.persona, context_config, req.default_model, now, now),
            )

            # 关联表
            for i, sid in enumerate(req.skill_ids):
                await db.execute(
                    "INSERT OR IGNORE INTO agent_skills (agent_id, skill_id, sort_order) VALUES (?, ?, ?)",
                    (agent_id, sid, i),
                )
            for tn in req.tool_names:
                await db.execute(
                    "INSERT OR IGNORE INTO agent_tools (agent_id, tool_name) VALUES (?, ?)",
                    (agent_id, tn),
                )
            for rid in req.rule_ids:
                await db.execute(
                    "INSERT OR IGNORE INTO agent_rules (agent_id, rule_id) VALUES (?, ?)",
                    (agent_id, rid),
                )

            await db.commit()
        except Exception:
            await db.execute("ROLLBACK")
            raise

        row = await db.execute_fetchall("SELECT * FROM agents WHERE id = ?", (agent_id,))
        row = row[0]
        skill_ids, tool_names, rule_ids = await _fetch_associations(db, agent_id)

    return _row_to_response(row, skill_ids, tool_names, rule_ids)


# ═══════════════════════════════════════════
# PUT /api/v1/settings/agents/{id} — 更新
# ═══════════════════════════════════════════

@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(agent_id: str, req: AgentUpdate):
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT * FROM agents WHERE id = ?", (agent_id,))
        if not rows:
            raise HTTPException(404, f"Agent '{agent_id}' 不存在")

        existing = rows[0]
        now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

        # 构建更新字段
        name = req.name if req.name is not None else existing["name"]
        persona = req.persona if req.persona is not None else existing["persona"]
        context_config = json.dumps(req.context_config, ensure_ascii=False) if req.context_config is not None else existing["context_config"]
        default_model = req.default_model if req.default_model is not None else existing["default_model"]

        # 名称唯一性检查（排除自身）
        if req.name is not None and req.name != existing["name"]:
            dup = await db.execute_fetchall("SELECT id FROM agents WHERE name = ? AND id != ?", (req.name, agent_id))
            if dup:
                raise HTTPException(409, f"Agent '{req.name}' 已存在")

        await db.execute("BEGIN")
        try:
            await db.execute(
                "UPDATE agents SET name = ?, persona = ?, context_config = ?, default_model = ?, updated_at = ? WHERE id = ?",
                (name, persona, context_config, default_model, now, agent_id),
            )

            # 关联表：先删后插
            if req.skill_ids is not None:
                await db.execute("DELETE FROM agent_skills WHERE agent_id = ?", (agent_id,))
                for i, sid in enumerate(req.skill_ids):
                    await db.execute(
                        "INSERT OR IGNORE INTO agent_skills (agent_id, skill_id, sort_order) VALUES (?, ?, ?)",
                        (agent_id, sid, i),
                    )
            if req.tool_names is not None:
                await db.execute("DELETE FROM agent_tools WHERE agent_id = ?", (agent_id,))
                for tn in req.tool_names:
                    await db.execute(
                        "INSERT OR IGNORE INTO agent_tools (agent_id, tool_name) VALUES (?, ?)",
                        (agent_id, tn),
                    )
            if req.rule_ids is not None:
                await db.execute("DELETE FROM agent_rules WHERE agent_id = ?", (agent_id,))
                for rid in req.rule_ids:
                    await db.execute(
                        "INSERT OR IGNORE INTO agent_rules (agent_id, rule_id) VALUES (?, ?)",
                        (agent_id, rid),
                    )

            await db.commit()
        except Exception:
            await db.execute("ROLLBACK")
            raise

        updated = await db.execute_fetchall("SELECT * FROM agents WHERE id = ?", (agent_id,))
        updated = updated[0]
        skill_ids, tool_names, rule_ids = await _fetch_associations(db, agent_id)

    return _row_to_response(updated, skill_ids, tool_names, rule_ids)


# ═══════════════════════════════════════════
# DELETE /api/v1/settings/agents/{id} — 删除
# ═══════════════════════════════════════════

@router.delete("/{agent_id}")
async def delete_agent(agent_id: str):
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT * FROM agents WHERE id = ?", (agent_id,))
        if not rows:
            raise HTTPException(404, f"Agent '{agent_id}' 不存在")

        if rows[0]["is_system"]:
            raise HTTPException(403, "系统 Agent 不可删除")

        await db.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
        await db.commit()

    return {"success": True, "deleted": agent_id}


# ═══════════════════════════════════════════
# POST /api/v1/settings/agents/{id}/test — 测试运行
# ═══════════════════════════════════════════

@router.post("/{agent_id}/test")
async def test_agent(agent_id: str, req: TestAgentRequest = TestAgentRequest()):
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT * FROM agents WHERE id = ?", (agent_id,))
        if not rows:
            raise HTTPException(404, f"Agent '{agent_id}' 不存在")
        agent = rows[0]

    from infrastructure.ai.llm_client import chat

    try:
        result = await chat(
            system_prompt=agent["persona"],
            user_message=req.instruction,
            model=agent["default_model"] or "deepseek-v3",
            temperature=0.7,
            max_tokens=1024,
            mock_key="test",
        )
    except Exception as e:
        logger.warning("Agent test 调用失败: %s", e)
        raise HTTPException(502, f"Agent 调用失败: {e}")

    return {
        "agent_id": agent_id,
        "agent_name": agent["name"],
        "instruction": req.instruction,
        "response": result["choices"][0]["message"]["content"],
    }
