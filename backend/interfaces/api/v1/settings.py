"""设置 API — 全局配置读写 + AI 配置状态检测

最高优先级：数据库 settings 表。启动时扫描环境变量，前端据此显示配置状态。
"""
import os
import logging
import asyncio
import aiosqlite
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_db
from infrastructure.ai.providers.provider_factory import LLMProviderFactory
from infrastructure.ai.providers.base import GenerationConfig
from subculture.services import embedding_service

logger = logging.getLogger("shuxia.settings_api")
router = APIRouter(prefix="/api/settings", tags=["设置"])

# ── AI 配置键名映射 ──
AI_CONFIG_KEYS = {
    "llm_api_key":     ("LLM_API_KEY",     "大模型 API Key"),
    "llm_base_url":    ("LLM_BASE_URL",    "大模型接口地址"),
    "llm_model":       ("LLM_MODEL",       "大模型名称"),
    "embedding_api_key": ("SHUXIA_EMBEDDING_KEY",  "Embedding API Key"),
    "embedding_base_url":("SHUXIA_EMBEDDING_URL",  "Embedding 接口地址"),
    "embedding_model":   ("SHUXIA_EMBEDDING_MODEL","Embedding 模型名"),
}


class SettingValue(BaseModel):
    key: str
    value: str


class PatchSettingsRequest(BaseModel):
    data_dir: str = ""
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""
    embedding_api_key: str = ""
    embedding_base_url: str = ""
    embedding_model: str = ""


# ═══════════════════════════════════════════
# GET /api/settings — 返回所有设置
# ═══════════════════════════════════════════

@router.get("")
async def get_settings():
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT key, value FROM settings")
        result = {r["key"]: r["value"] for r in rows}
    return result


# ═══════════════════════════════════════════
# PATCH /api/settings — 批量更新设置
# ═══════════════════════════════════════════

@router.patch("")
async def patch_settings(req: PatchSettingsRequest):
    updates: dict[str, str] = {}
    if req.data_dir:
        updates["data_dir"] = req.data_dir
    for db_key, (env_key, _) in AI_CONFIG_KEYS.items():
        val = getattr(req, db_key, "")
        if val:
            updates[db_key] = val

    if not updates:
        raise HTTPException(400, "没有可更新的字段")

    async with get_db() as db:
        for key, val in updates.items():
            await db.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = ?",
                (key, val, val),
            )
        await db.commit()

    return {"success": True, "updated": list(updates.keys())}


# ═══════════════════════════════════════════
# GET /api/settings/ai-status — AI 配置状态
# ═══════════════════════════════════════════

@router.get("/ai-status")
async def get_ai_status():
    """扫描环境变量 + DB，返回每项 AI 配置的状态。

    优先级：DB settings > 环境变量。环境变量仅用于"预填充"提示。
    """
    items = []
    for db_key, (env_key, label) in AI_CONFIG_KEYS.items():
        env_val = os.environ.get(env_key, "")
        db_val = ""

        try:
            async with get_db() as db:
                rows = await db.execute_fetchall(
                    "SELECT value FROM settings WHERE key = ?", (db_key,)
                )
                if rows:
                    db_val = rows[0]["value"] or ""
        except Exception:
            pass

        # 状态判定
        if db_val:
            source = "database"
            configured = True
            display_value = db_val[:4] + "****" if "key" in db_key.lower() and len(db_val) > 8 else db_val
        elif env_val:
            source = "env"
            configured = True
            display_value = env_val[:4] + "****" if "key" in db_key.lower() and len(env_val) > 8 else env_val
        else:
            source = "none"
            configured = False
            display_value = ""

        items.append({
            "key": db_key,
            "env_key": env_key,
            "label": label,
            "configured": configured,
            "source": source,
            "display_value": display_value,
        })

    all_configured = all(it["configured"] for it in items)
    return {
        "all_configured": all_configured,
        "items": items,
    }


# ═══════════════════════════════════════════
# POST /api/settings/ai-test — 测试 AI 连接
# ═══════════════════════════════════════════

async def _get_effective_config() -> dict[str, str]:
    """获取当前生效的 AI 配置（DB 优先于环境变量）"""
    result: dict[str, str] = {}
    for db_key, (env_key, _) in AI_CONFIG_KEYS.items():
        db_val = ""
        try:
            async with get_db() as db:
                rows = await db.execute_fetchall(
                    "SELECT value FROM settings WHERE key = ?", (db_key,)
                )
                if rows:
                    db_val = rows[0]["value"] or ""
        except Exception:
            pass
        result[db_key] = db_val or os.environ.get(env_key, "")
    return result


@router.post("/ai-test")
async def test_ai_connection():
    """测试 LLM 和 Embedding 连接是否可用。"""
    cfg = await _get_effective_config()

    llm_ok = False
    llm_msg = "未配置"
    embedding_ok = False
    embedding_msg = "未配置"

    # ── 测试 LLM ──
    llm_key = cfg.get("llm_api_key", "")
    llm_base = cfg.get("llm_base_url", "")
    llm_model = cfg.get("llm_model", "")
    if llm_key:
        try:
            factory = LLMProviderFactory()
            provider = factory.create(
                provider="openai",
                api_key=llm_key,
                api_base=llm_base or "https://api.openai.com/v1",
                model=llm_model or "gpt-4o",
            )
            # 用极短参数做探测，避免消耗过多 token
            config = GenerationConfig(
                model=llm_model or "gpt-4o",
                max_tokens=5,
                temperature=0.1,
            )
            result = await asyncio.wait_for(
                provider.generate("Say hi", config),
                timeout=15,
            )
            if result.content or result.model:
                llm_ok = True
                llm_msg = f"连接成功（模型: {result.model or llm_model}）"
            else:
                llm_msg = "返回为空"
        except asyncio.TimeoutError:
            llm_msg = "请求超时（15s）"
        except Exception as e:
            llm_msg = f"连接失败: {e}"
            logger.warning("LLM 连接测试失败: %s", e)

    # ── 测试 Embedding ──
    emb_key = cfg.get("embedding_api_key", "")
    emb_base = cfg.get("embedding_base_url", "")
    emb_model = cfg.get("embedding_model", "")
    if emb_base and emb_key:
        try:
            # 临时覆写全局客户端配置做探测
            orig_base = embedding_service.EMBEDDING_BASE_URL
            orig_key = embedding_service.EMBEDDING_API_KEY
            orig_model = embedding_service.EMBEDDING_MODEL
            orig_client = embedding_service._client

            embedding_service.EMBEDDING_BASE_URL = emb_base
            embedding_service.EMBEDDING_API_KEY = emb_key
            embedding_service.EMBEDDING_MODEL = emb_model or "text-embedding-3-small"
            embedding_service._client = None

            vecs = await asyncio.wait_for(
                embedding_service.embed(["ping"]),
                timeout=10,
            )
            if vecs and len(vecs) > 0 and len(vecs[0]) > 0:
                embedding_ok = True
                embedding_msg = f"连接成功（维度: {len(vecs[0])}）"
            else:
                embedding_msg = "返回为空"
        except asyncio.TimeoutError:
            embedding_msg = "请求超时（10s）"
        except Exception as e:
            embedding_msg = f"连接失败: {e}"
            logger.warning("Embedding 连接测试失败: %s", e)
        finally:
            # 恢复全局配置
            embedding_service.EMBEDDING_BASE_URL = orig_base
            embedding_service.EMBEDDING_API_KEY = orig_key
            embedding_service.EMBEDDING_MODEL = orig_model
            embedding_service._client = orig_client

    return {
        "llm_ok": llm_ok,
        "llm_message": llm_msg,
        "embedding_ok": embedding_ok,
        "embedding_message": embedding_msg,
    }


# ═══════════════════════════════════════════
# GET /api/settings/index/status — 索引状态（真实 ChromaDB 覆盖率）
# ═══════════════════════════════════════════

@router.get("/index/status")
async def get_index_status():
    """返回文档索引状态（基于 ChromaDB 真实数据 + documents 表）。

    覆盖率 = 已索引文档数 / 总文档数。
    """
    from subculture.services import chroma_store

    # 1. SQLite documents 表按 package 统计总文档数
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT package_id, COUNT(*) AS cnt FROM documents GROUP BY package_id"
        )
        total_by_pkg = {r["package_id"]: r["cnt"] for r in rows}

    total_documents = sum(total_by_pkg.values())

    # 2. ChromaDB 各 pkg_* 集合的文档数
    indexed_by_pkg = chroma_store.get_all_collection_counts()
    indexed_documents = sum(indexed_by_pkg.get(pid, 0) for pid in total_by_pkg)

    # 3. 覆盖率
    coverage = round(indexed_documents / total_documents, 4) if total_documents > 0 else 0.0

    # 4. 未索引/部分索引的包
    unindexed = [
        {
            "package_id": pid,
            "total": total_by_pkg[pid],
            "indexed": indexed_by_pkg.get(pid, 0),
            "missing": total_by_pkg[pid] - indexed_by_pkg.get(pid, 0),
        }
        for pid in total_by_pkg
        if indexed_by_pkg.get(pid, 0) < total_by_pkg[pid]
    ]

    return {
        "total_documents": total_documents,
        "indexed_documents": indexed_documents,
        "coverage": coverage,
        "packages": {
            pid: {"total": total_by_pkg[pid], "indexed": indexed_by_pkg.get(pid, 0)}
            for pid in total_by_pkg
        },
        "unindexed": unindexed,
    }


# ═══════════════════════════════════════════
# 模型配置 API — W05 后端 (L4-265)
# ═══════════════════════════════════════════

# 预定义 5 个模型（与前端 useModelRouter 对齐）
_PREDEFINED_MODELS = [
    {"id": "gpt-4o",              "name": "GPT-4o",              "provider": "openai"},
    {"id": "claude-3.5-sonnet",   "name": "Claude 3.5 Sonnet",   "provider": "anthropic"},
    {"id": "deepseek-chat",       "name": "DeepSeek Chat",       "provider": "deepseek"},
    {"id": "qwen-max",            "name": "Qwen Max",            "provider": "alibaba"},
    {"id": "gemini-2.0-flash",    "name": "Gemini 2.0 Flash",    "provider": "google"},
]

_MODEL_API_KEY_PREFIX = "model.api_key."
_MODEL_DEFAULT_KEY = "model.default"


async def _get_model_db_values(db) -> dict[str, str]:
    """读取所有模型相关设置（以 model. 为前缀）"""
    rows = await db.execute_fetchall(
        "SELECT key, value FROM settings WHERE key LIKE 'model.%'"
    )
    return {r["key"]: r["value"] for r in rows}


class ModelTestRequest(BaseModel):
    model_id: str
    api_key: str = ""
    base_url: str = ""


class ModelUpdateRequest(BaseModel):
    api_key: str | None = None
    base_url: str | None = None
    is_default: bool | None = None


# ═══════════════════════════════════════════
# GET /api/settings/models
# ═══════════════════════════════════════════

@router.get("/models")
async def list_models():
    """列出全部 5 个预定义模型及其配置状态。"""
    async with get_db() as db:
        db_vals = await _get_model_db_values(db)

    default_model = db_vals.get(_MODEL_DEFAULT_KEY, "")

    models = []
    for m in _PREDEFINED_MODELS:
        key_field = f"{_MODEL_API_KEY_PREFIX}{m['id']}"
        models.append({
            **m,
            "has_api_key": bool(db_vals.get(key_field, "")),
            "base_url": db_vals.get(f"model.base_url.{m['id']}", ""),
            "is_default": m["id"] == default_model,
        })

    return {"models": models}


# ═══════════════════════════════════════════
# POST /api/settings/models/test
# ═══════════════════════════════════════════

@router.post("/models/test")
async def test_model_connection(req: ModelTestRequest):
    """测试指定模型的 API Key 是否有效（尝试一次真实 API 调用）。"""
    # 验证 model_id 有效
    known_ids = {m["id"] for m in _PREDEFINED_MODELS}
    if req.model_id not in known_ids:
        return {"success": False, "message": f"未知模型: {req.model_id}"}

    if not req.api_key:
        return {"success": False, "message": "未提供 API Key"}

    try:
        from infrastructure.ai.providers.provider_factory import LLMProviderFactory
        from infrastructure.ai.providers.base import GenerationConfig

        # 根据 provider 选择对应的 provider_name
        provider_map = {
            "gpt-4o": "openai",
            "claude-3.5-sonnet": "anthropic",
            "deepseek-chat": "deepseek",
            "qwen-max": "alibaba",
            "gemini-2.0-flash": "google",
        }
        provider_name = provider_map.get(req.model_id, "openai")
        base_url = req.base_url or ""

        factory = LLMProviderFactory()
        provider = factory.create(
            provider=provider_name,
            api_key=req.api_key,
            api_base=base_url or None,
            model=req.model_id,
        )

        config = GenerationConfig(
            model=req.model_id,
            max_tokens=5,
            temperature=0.1,
        )
        result = await asyncio.wait_for(
            provider.generate("Hi", config),
            timeout=15,
        )
        if result.content or result.model:
            return {"success": True, "message": "连接成功"}

        return {"success": False, "message": "返回为空"}
    except asyncio.TimeoutError:
        return {"success": False, "message": "请求超时 (15s)"}
    except Exception as e:
        logger.warning("模型连接测试失败 (%s): %s", req.model_id, e)
        return {"success": False, "message": f"连接失败: {e}"}


# ═══════════════════════════════════════════
# PUT /api/settings/models/{model_id}
# ═══════════════════════════════════════════

@router.put("/models/{model_id}")
async def update_model(model_id: str, req: ModelUpdateRequest):
    """更新模型 API Key / Base URL / 默认状态。"""
    known_ids = {m["id"] for m in _PREDEFINED_MODELS}
    if model_id not in known_ids:
        raise HTTPException(404, detail={
            "success": False,
            "message": f"未知模型: {model_id}",
            "code": "NOT_FOUND",
        })

    async with get_db() as db:
        if req.api_key is not None:
            await db.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = ?",
                (f"{_MODEL_API_KEY_PREFIX}{model_id}", req.api_key, req.api_key),
            )
        if req.base_url is not None:
            await db.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = ?",
                (f"model.base_url.{model_id}", req.base_url, req.base_url),
            )
        if req.is_default is True:
            await db.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = ?",
                (_MODEL_DEFAULT_KEY, model_id, model_id),
            )
        await db.commit()

    return {"success": True, "message": "更新成功"}
