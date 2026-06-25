"""文档查看服务"""
import json
import logging
import re
from pathlib import Path
from typing import List, Optional

import aiosqlite

from database import get_db, DATA_DIR
from subculture.services.chroma_store import search as chroma_search

logger = logging.getLogger("shuxia.document")

PACKAGES_DIR = DATA_DIR / "packages"


async def list_docs(package_id: str) -> List[dict]:
    """获取包的文档列表"""
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT file, title, category, description, load_triggers FROM documents WHERE package_id = ? ORDER BY file",
            (package_id,)
        )
    return [
        {
            "file": r["file"],
            "title": r["title"],
            "category": r["category"],
            "description": r["description"],
            "load_triggers": json.loads(r["load_triggers"] or "[]")
        }
        for r in rows
    ]


async def get_doc_content(package_id: str, file_name: str) -> Optional[dict]:
    """获取文档内容和元数据"""
    # 从数据库获取元数据
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT * FROM documents WHERE package_id = ? AND file = ?",
            (package_id, file_name)
        )
        if not rows:
            return None
        doc = rows[0]
    
    # 获取包 slug
    async with get_db() as db:
        pkg_rows = await db.execute_fetchall("SELECT slug FROM packages WHERE id = ?", (package_id,))
        if not pkg_rows:
            return None
        slug = pkg_rows[0][0]
    
    # 从文件系统读取内容
    doc_path = PACKAGES_DIR / slug / "docs" / file_name
    if not doc_path.exists():
        return None
    
    with open(doc_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    return {
        "file": file_name,
        "title": doc["title"],
        "category": doc["category"],
        "description": doc["description"],
        "load_triggers": json.loads(doc["load_triggers"] or "[]"),
        "content": content,
    }


async def search_docs(package_id: str, query: str) -> List[dict]:
    """语义搜索文档 — ChromaDB，不可用时降级子串搜索"""
    async with get_db() as db:
        pkg_rows = await db.execute_fetchall("SELECT slug FROM packages WHERE id = ?", (package_id,))
        if not pkg_rows:
            return []
        slug = pkg_rows[0][0]

    try:
        chroma_results = chroma_search(package_id, query, k=5)
        if chroma_results:
            docs_dir = PACKAGES_DIR / slug / "docs"
            items = []
            async with get_db() as db:
                for cr in chroma_results:
                    doc_path = docs_dir / cr["file"]
                    if not doc_path.exists():
                        continue
                    try:
                        content = doc_path.read_text(encoding="utf-8")
                        meta_rows = await db.execute_fetchall(
                            "SELECT title FROM documents WHERE package_id = ? AND file = ?",
                            (package_id, cr["file"])
                        )
                        title = meta_rows[0][0] if meta_rows else doc_path.stem
                        items.append({
                            "file": cr["file"],
                            "title": title,
                            "score": cr["score"],
                            "matches": [{"line_num": 1, "text": content[:200].strip()[:120]}],
                        })
                    except Exception as e:
                        logger.warning("搜索结果项 %s 处理失败，跳过: %s", cr.get("file", "?"), e)
                        continue
            return items
    except Exception as e:
        logger.warning("ChromaDB 语义搜索失败（降级子串搜索）: %s", e)

    return await _substring_search(package_id, slug, query)


async def _substring_search(package_id: str, slug: str, query: str) -> List[dict]:
    """子串搜索（降级方案）"""
    results = []
    docs_dir = PACKAGES_DIR / slug / "docs"
    if not docs_dir.exists():
        return []

    query_lower = query.lower()
    for doc_file in sorted(docs_dir.glob("*.md")):
        try:
            content = doc_file.read_text(encoding="utf-8")
            if query_lower in content.lower():
                lines = content.split("\n")
                matches = []
                for i, line in enumerate(lines):
                    if query_lower in line.lower():
                        matches.append({"line_num": i + 1, "text": line.strip()[:120]})
                        if len(matches) >= 10:
                            break
                if matches:
                    results.append({
                        "file": doc_file.name,
                        "title": _extract_title(content) or doc_file.stem,
                        "matches": matches,
                    })
        except Exception as e:
            logger.warning("子串搜索读取 %s 失败，跳过: %s", doc_file.name, e)
            continue

    return results


def _extract_title(content: str) -> Optional[str]:
    """从 Markdown 内容提取第一个 h1"""
    m = re.match(r"^#\s+(.+)$", content.strip(), re.MULTILINE)
    return m.group(1).strip() if m else None
