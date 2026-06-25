"""
ChromaDB 向量存储 — 替代手写的 SQLite + cosine_similarity

轮子：chromadb（持久化向量数据库）+ chromadb.utils.embedding_functions（OpenAI 兼容）
"""
import logging
import os
from pathlib import Path
from typing import List

import chromadb
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction

from database import DATA_DIR

logger = logging.getLogger("shuxia.chroma")

EMBEDDING_BASE_URL = os.environ.get("SHUXIA_EMBEDDING_URL", "")
EMBEDDING_MODEL = os.environ.get("SHUXIA_EMBEDDING_MODEL", "text-embedding-bge-m3")
EMBEDDING_API_KEY = os.environ.get("SHUXIA_EMBEDDING_KEY", "")

_chroma_path: Path = DATA_DIR / "chroma_db"
_embedding_fn = None

_client: "chromadb.PersistentClient | None" = None


def _get_embedding_fn():
    """延迟初始化 embedding function（避免导入时缺少 API key 导致崩溃）"""
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = OpenAIEmbeddingFunction(
            api_key=EMBEDDING_API_KEY,
            api_base=EMBEDDING_BASE_URL,
            model_name=EMBEDDING_MODEL,
        )
    return _embedding_fn


def _get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(_chroma_path))
    return _client


def get_collection(package_id: str) -> chromadb.Collection:
    """获取包对应的向量集合（不存在则创建）"""
    return _get_client().get_or_create_collection(
        name=f"pkg_{package_id}",
        embedding_function=_get_embedding_fn(),
        metadata={"hnsw:space": "cosine"},
    )


def add_documents(package_id: str, ids: List[str], documents: List[str], metadatas: List[dict]) -> None:
    """导入时：批量添加文档向量"""
    if not documents:
        return
    collection = get_collection(package_id)
    # ChromaDB 自动调 embedding_fn 生成向量
    collection.add(ids=ids, documents=documents, metadatas=metadatas)


def search(package_id: str, query: str, k: int = 5) -> List[dict]:
    """语义搜索：query → 向量 → 余弦相似度 top-k"""
    collection = get_collection(package_id)
    results = collection.query(query_texts=[query], n_results=k)
    items = []
    if results.get("ids") and results["ids"][0]:
        for i in range(len(results["ids"][0])):
            items.append({
                "id": results["ids"][0][i],
                "file": results["ids"][0][i],
                "score": round(results["distances"][0][i], 4) if results.get("distances") else 0.0,
                "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
            })
    return items


def get_all_collection_counts() -> dict:
    """返回所有 pkg_* 集合的文档数 {package_id: count}。

    用于索引健康面板统计真实覆盖率。
    """
    result: dict[str, int] = {}
    try:
        client = _get_client()
        collections = client.list_collections()
        for col in collections:
            name = col.name if hasattr(col, "name") else str(col)
            if not name.startswith("pkg_"):
                continue
            pkg_id = name[4:]
            try:
                result[pkg_id] = col.count() if hasattr(col, "count") else client.get_collection(name).count()
            except Exception as e:
                logger.warning("读取集合 %s 计数失败: %s", name, e)
                result[pkg_id] = 0
    except Exception as e:
        logger.warning("列举 ChromaDB 集合失败: %s", e)
    return result


def delete_package(package_id: str) -> None:
    """删除包的向量集合"""
    try:
        _get_client().delete_collection(name=f"pkg_{package_id}")
    except Exception as e:
        logger.warning("删除包 %s 的向量集合失败（可能已不存在）: %s", package_id, e)

def delete_document(package_id: str, doc_id: str) -> None:
    """删除单个文档向量"""
    try:
        collection = get_collection(package_id)
        collection.delete(ids=[doc_id])
    except Exception as e:
        logger.warning("删除文档 %s 的向量失败: %s", doc_id, e)
