"""亚文化库同步服务 — extract 内核与 reparse 同步事务（D2/D3）。

将 extract_library 路由的内核下沉为 extract_library_inner，供：
  - interfaces/api/v1/subculture.py::extract_library 路由调用
  - subculture/routers/packages.py::api_reparse_package 同步事务调用（D3）

避免路由层承担业务逻辑，spec L1-051 Open Question 2 已提议此下沉。
"""
import json
import logging
import uuid
from typing import Any

from database import get_db

logger = logging.getLogger("shuxia.library_sync")

# 亚文化包文档分类 → 库类型映射（与 subculture.py 保持一致）
_CATEGORY_TO_TYPE: dict[str, str] = {
    "physics": "terminology",
    "technique": "terminology",
    "culture": "meme",
    "style": "style",
    "character": "reference",
    "faction": "reference",
    "geography": "reference",
    "economy": "reference",
    "meta": "preference",
}


async def extract_library_inner(db, package_id: str) -> dict[str, Any]:
    """从亚文化包提取高频片段到库的内核逻辑（D2 双层存储 + 幂等去重）。

    参数：
      db: 已打开的 aiosqlite 连接（由调用方管理事务）
      package_id: 亚文化包 ID

    返回：
      {"extracted": [...], "created_count": int}
      - extracted: 每个分类的提取结果（type/name/entries/skipped）
      - created_count: 实际新建条目数（不含 skipped）

    幂等：已存在 (name, type, source_package_id) 的条目跳过。
    """
    # 验证包存在并取包名
    pkg_rows = await db.execute_fetchall(
        "SELECT id, name FROM packages WHERE id = ?", (package_id,)
    )
    if not pkg_rows:
        raise ValueError(f"Package not found: {package_id}")
    pkg_name = pkg_rows[0]["name"]

    # 读取包文档，按分类聚合
    doc_rows = await db.execute_fetchall(
        "SELECT file, title, category, description, load_triggers, content "
        "FROM documents WHERE package_id = ? ORDER BY file",
        (package_id,),
    )

    # 读取已存在的该包库条目（用于幂等去重）
    existing_rows = await db.execute_fetchall(
        "SELECT name, type FROM subculture_library WHERE source_package_id = ?",
        (package_id,),
    )
    existing_keys = {(r["name"], r["type"]) for r in existing_rows}

    # 按分类分组文档
    cat_docs: dict[str, list[dict]] = {}
    for row in doc_rows:
        cat = row["category"] or "meta"
        cat_docs.setdefault(cat, []).append({
            "file": row["file"],
            "title": row["title"] or row["file"],
            "description": row["description"] or "",
            "load_triggers": json.loads(row["load_triggers"] or "[]"),
            "content": row["content"] or "",
        })

    extracted: list[dict] = []
    created_items: list[tuple] = []  # (id, type, name, content_json, tags_json, package_id, source_doc_file)

    for cat, docs in cat_docs.items():
        lib_type = _CATEGORY_TO_TYPE.get(cat, "reference")
        lib_name = f"{pkg_name} · {cat}"

        # 幂等：已存在则跳过
        if (lib_name, lib_type) in existing_keys:
            extracted.append({
                "type": lib_type,
                "name": lib_name,
                "entries": len(docs),
                "skipped": True,
            })
            continue

        # 构建条目内容：每个文档一个 entry（D2: entry 级 source_doc_file）
        entries = []
        for d in docs:
            entry: dict[str, Any] = {
                "key": d["title"],
                "value": d["description"] or d["content"][:200],
                "tags": d["load_triggers"],
                "examples": [],
                "source_doc_file": d["file"],  # D2 entry 级
            }
            entries.append(entry)

        # D2 表级 source_doc_file = docs[0].file（已 ORDER BY file，首文件）
        table_source_doc_file = docs[0]["file"] if docs else None

        item_id = uuid.uuid4().hex[:12]
        content_json = json.dumps({"entries": entries}, ensure_ascii=False)
        tags_json = json.dumps([cat], ensure_ascii=False)
        created_items.append(
            (item_id, lib_type, lib_name, content_json, tags_json, package_id, table_source_doc_file)
        )
        extracted.append({
            "type": lib_type,
            "name": lib_name,
            "entries": len(docs),
            "skipped": False,
        })

    # 批量写入（D2: INSERT 列扩展含 source_doc_file）
    if created_items:
        await db.executemany(
            "INSERT INTO subculture_library "
            "(id, type, name, content, tags, source_package_id, source_doc_file) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            created_items,
        )

    created_count = sum(1 for e in extracted if not e.get("skipped"))
    return {"extracted": extracted, "created_count": created_count}


async def sync_library_on_reparse(db, package_id: str) -> dict[str, int]:
    """reparse 后同步重建库条目（D3 全删全建 + 事务）。

    在调用方已开启的事务内执行：
      1. 删除该包 extract 产生的旧条目（source_doc_file IS NOT NULL）
      2. 重跑 extract_library_inner 重建
      3. 返回 {deleted_items, created_items} 计数

    失败时由调用方 ROLLBACK；本函数不 COMMIT/ROLLBACK。
    手工条目（source_doc_file IS NULL）保留（spec L1-051 scenario 7）。
    """
    # 1. 删除 extract 产生的旧条目（保留手工条目）
    cursor = await db.execute(
        "DELETE FROM subculture_library "
        "WHERE source_package_id = ? AND source_doc_file IS NOT NULL",
        (package_id,),
    )
    deleted_items = cursor.rowcount

    # 2. 重跑 extract 内核重建
    result = await extract_library_inner(db, package_id)
    created_items = result["created_count"]

    return {"deleted_items": deleted_items, "created_items": created_items}
