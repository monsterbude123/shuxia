"""
Embedding 服务 — 封装 BGE-M3 向量化 API（OpenAI 兼容）

轮子：openai（客户端）+ numpy（余弦相似度）
"""
import logging
import os
import time
from typing import List, Optional

import numpy as np
from openai import OpenAI

logger = logging.getLogger("shuxia.embedding")

# 配置（后续可迁移到 settings 表）
EMBEDDING_BASE_URL = os.environ.get("SHUXIA_EMBEDDING_URL", "http://localhost:1234/v1")
EMBEDDING_MODEL = os.environ.get("SHUXIA_EMBEDDING_MODEL", "text-embedding-bge-m3")
EMBEDDING_API_KEY = os.environ.get("SHUXIA_EMBEDDING_KEY", "")
EMBEDDING_DIM = 1024
EMBEDDING_TIMEOUT = 5  # 探测/请求超时（秒）
EMBEDDING_AVAILABILITY_CACHE_TTL = 60  # 可用性探测缓存（秒）

_client: Optional[OpenAI] = None
_available: Optional[bool] = None  # None=未探测, True/False=已知状态
_available_checked_at: Optional[float] = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            base_url=EMBEDDING_BASE_URL,
            api_key=EMBEDDING_API_KEY,
            timeout=EMBEDDING_TIMEOUT,
        )
    return _client


async def embed(texts: List[str]) -> List[List[float]]:
    """批量文本 → 向量列表（BGE-M3, 1024 维）"""
    if not texts:
        return []
    # 截断过长文本（BGE-M3 token limit ~8192）
    truncated = [t[:8000] for t in texts]
    resp = _get_client().embeddings.create(model=EMBEDDING_MODEL, input=truncated)
    return [d.embedding for d in resp.data]


async def check_available() -> bool:
    """探测 embedding API 是否可用（带 60 秒缓存，避免反复超时）"""
    global _available, _available_checked_at
    now = time.time()
    if _available is True:
        return True
    if _available is False and _available_checked_at is not None:
        if now - _available_checked_at < EMBEDDING_AVAILABILITY_CACHE_TTL:
            return False
    try:
        await embed(["ping"])
        _available = True
        _available_checked_at = now
        return True
    except Exception as e:
        _available = False
        _available_checked_at = now
        logger.warning("embedding API 探测失败（降级到关键词方案）: %s", e)
        return False


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """numpy 余弦相似度（仅分类/术语验证内部使用，搜索用 ChromaDB）"""
    an, bn = np.array(a, dtype=np.float64), np.array(b, dtype=np.float64)
    na, nb = np.linalg.norm(an), np.linalg.norm(bn)
    return 0.0 if na == 0 or nb == 0 else float(np.dot(an, bn) / (na * nb))


# ============================================================
#  分类：类别原型向量（懒加载缓存）
# ============================================================
CATEGORY_PROTOTYPES = {
    "physics":     "物理法则 灵子能量 L场耦合 灵压环境 修炼境界 公理 定律 灵气 修为 能量守恒 灵子假说 灵场物理",
    "faction":     "势力 宗门 家族 商会 正道 魔道 妖族 组织架构 权力格局 势力版图 门派关系 利益冲突",
    "character":   "角色 人物 性格 外貌 能力 技能 人物关系 角色设定 人物档案 行为模式 对话风格",
    "economy":     "经济 灵石 丹药 资源 物价 交易 市场 产业 供应链 价值评估 灵石矿脉 商会贸易",
    "geography":   "地图 地理 地形 大陆 区域 气候 城市 交通 空间尺度 跨洲移动 环境特征 地貌",
    "technique":   "功法 技能 战斗 百艺 装备 法器 科技树 突破 修真体系 修真生物学 经脉 炼丹 阵法",
    "culture":     "亚文化 社会 讽刺 阶层 文化习俗 历史 传统 价值观 风俗 礼仪 观念冲突",
    "style":       "文风 塑造原则 叙事 禁忌 写作技巧 表达方式 修辞 语言风格 描写手法 对白设计",
    "meta":        "映射 参考 定义 宪法 底层规则 索引 术语 概念 世界观架构 元规则 设计文档 总纲",
}

_category_embeddings: Optional[dict] = None  # {key: [float x 1024]}


async def _ensure_category_embeddings():
    """懒加载类别原型向量"""
    global _category_embeddings
    if _category_embeddings is not None:
        return
    keys = list(CATEGORY_PROTOTYPES.keys())
    texts = list(CATEGORY_PROTOTYPES.values())
    try:
        vecs = await embed(texts)
        _category_embeddings = dict(zip(keys, vecs))
    except Exception as e:
        logger.warning("类别原型向量加载失败（降级到关键词方案）: %s", e)
        _category_embeddings = {}


async def classify_document(text: str) -> str:
    """根据文本内容推断文档分类（embedding 方案）"""
    await _ensure_category_embeddings()
    if not _category_embeddings:
        return "meta"  # 不可用时返回兜底，上游会 fallback
    try:
        text_vecs = await embed([text[:2000]])
        text_vec = text_vecs[0]
        best_cat = None
        best_sim = -1.0
        for cat_key, cat_vec in _category_embeddings.items():
            sim = cosine_similarity(text_vec, cat_vec)
            if sim > best_sim:
                best_sim = sim
                best_cat = cat_key
        return best_cat or "meta"
    except Exception as e:
        logger.warning("文档分类 embedding 失败（返回 meta 兜底）: %s", e)
        return "meta"


# ============================================================
#  术语验证：两阶段扫描中的语义确认
# ============================================================
# 现代科技语境 vs 世界观语境的原型句子
TECH_CONTEXT_PROTOTYPES = [
    "电脑操作系统出现故障，需要重启系统才能解决",
    "数据库查询性能下降，扫描了300万条记录",
    "监控摄像头拍到了嫌疑人，系统自动报警",
    "程序员写了一段代码来自动化处理数据",
    "云端服务器的算力不足，带宽也受限",
]

WORLDBUILDING_CONTEXT_PROTOTYPES = [
    "这个世界的经济系统建立在灵石流通的基础上",
    "修真体系的构建逻辑遵循能量守恒公理",
    "宗门的名册记录了每一位弟子的修为信息",
    "这门功法的周天运行效率取决于经脉宽度",
    "神识追踪可以锁定百里内的灵场波动",
]

_tech_prototype_vecs: Optional[List[List[float]]] = None
_world_prototype_vecs: Optional[List[List[float]]] = None


async def _ensure_term_prototypes():
    global _tech_prototype_vecs, _world_prototype_vecs
    if _tech_prototype_vecs is not None:
        return
    try:
        vecs = await embed(TECH_CONTEXT_PROTOTYPES + WORLDBUILDING_CONTEXT_PROTOTYPES)
        n_tech = len(TECH_CONTEXT_PROTOTYPES)
        _tech_prototype_vecs = vecs[:n_tech]
        _world_prototype_vecs = vecs[n_tech:]
    except Exception as e:
        logger.warning("术语原型向量加载失败（术语语义确认将不可用）: %s", e)
        _tech_prototype_vecs = []
        _world_prototype_vecs = []


async def warmup():
    """预加载所有原型向量（建议 startup 事件调用）"""
    try:
        if await check_available():
            await _ensure_category_embeddings()
            await _ensure_term_prototypes()
            logger.info("warmup 完成")
        else:
            logger.info("API 不可用，跳过 warmup")
    except Exception as e:
        logger.warning("warmup 失败: %s", e)


async def is_modern_tech_context(line: str) -> Optional[bool]:
    """判断句子是否为现代科技语境（而非世界观描述）
    返回: True=现代科技, False=世界观, None=无法判断
    """
    await _ensure_term_prototypes()
    if not _tech_prototype_vecs or not _world_prototype_vecs:
        return None  # embedding 不可用，不做语义判断
    try:
        line_vecs = await embed([line[:500]])
        line_vec = line_vecs[0]
        tech_max = max(cosine_similarity(line_vec, tv) for tv in _tech_prototype_vecs)
        world_max = max(cosine_similarity(line_vec, wv) for wv in _world_prototype_vecs)
        return tech_max > world_max
    except Exception as e:
        logger.warning("术语语义确认失败（返回 None，保留为违规）: %s", e)
        return None
