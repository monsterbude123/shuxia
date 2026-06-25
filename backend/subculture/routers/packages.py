"""亚文化包管理 API — 委托业务逻辑到 package_service"""
import logging
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from subculture.services.package_service import (
    list_packages as svc_list_packages,
    get_package as svc_get_package,
    get_package_docs as svc_get_package_docs,
    delete_package as svc_delete_package,
    update_package_meta as svc_update_package_meta,
)
from database import PACKAGES_DIR
from subculture.services.document_service import list_docs

logger = logging.getLogger("shuxia.packages")

router = APIRouter(prefix="/api/packages", tags=["亚文化包管理"])


class UpdatePackageRequest(BaseModel):
    model_config = {"extra": "forbid"}
    name: str | None = None
    version: str | None = None
    author: str | None = None
    description: str | None = None


@router.get("")
async def api_list_packages(sort_by: str = "import_time", search: str = ""):
    packages = await svc_list_packages(sort_by=sort_by, search=search)
    return {"total": len(packages), "packages": packages}


@router.get("/{package_id}")
async def api_get_package(package_id: str):
    pkg = await svc_get_package(package_id)
    if not pkg:
        raise HTTPException(404, "包不存在")
    import yaml
    manifest = None
    manifest_path = PACKAGES_DIR / pkg.slug / "manifest.yaml"
    if manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = yaml.safe_load(f)
    docs = await svc_get_package_docs(package_id)
    return {"package": pkg, "manifest": manifest, "docs_list": docs}


@router.patch("/{package_id}")
async def api_update_package_meta(package_id: str, req: UpdatePackageRequest):
    pkg = await svc_update_package_meta(
        package_id,
        name=req.name or "",
        version=req.version or "",
        author=req.author or "",
        description=req.description or "",
    )
    if not pkg:
        raise HTTPException(404, "包不存在")
    return {"package": pkg}


@router.delete("/{package_id}")
async def api_delete_package(package_id: str):
    ok = await svc_delete_package(package_id)
    if not ok:
        raise HTTPException(404, "包不存在")
    return {"success": True, "message": "已删除"}


# ============================================================================

# ============================================================================
# 包结构：聚合包信息 + 分类文档 + 查询链
# ============================================================================
@router.get("/{package_id}/structure")
async def api_package_structure(package_id: str):
    """返回包结构（PackageStructure 页面所需数据）"""
    import aiosqlite, json, yaml
    from database import get_db, PACKAGES_DIR

    pkg = await svc_get_package(package_id)
    if not pkg:
        raise HTTPException(404, "包不存在")

    # 读取 manifest 获取 categories 和 query_chains
    manifest_path = PACKAGES_DIR / pkg.slug / "manifest.yaml"
    manifest_categories = []
    manifest_query_chains = []
    if manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest_data = yaml.safe_load(f)
        manifest_categories = manifest_data.get("docs", {}).get("categories", [])
        manifest_query_chains = manifest_data.get("docs", {}).get("query_chains", [])

    # 读取文档并按分类分组
    async with get_db() as db:
        doc_rows = await db.execute_fetchall(
            "SELECT file, title, category, description, load_triggers, content FROM documents WHERE package_id = ? ORDER BY file",
            (package_id,))

    # 构建分类→文档映射
    cat_label_map = {c["key"]: c.get("label", c["key"]) for c in manifest_categories}
    cat_docs: dict[str, list[dict]] = {}
    all_categories = set()
    for row in doc_rows:
        cat = row["category"] or "meta"
        all_categories.add(cat)
        if cat not in cat_docs:
            cat_docs[cat] = []
        content = row["content"] or ""
        cat_docs[cat].append({
            "file": row["file"],
            "title": row["title"] or row["file"],
            "category": cat,
            "content_preview": content[:600],
            "load_triggers": json.loads(row["load_triggers"] or "[]"),
        })

    categories = []
    for cat_key in sorted(all_categories):
        docs = cat_docs.get(cat_key, [])
        categories.append({
            "key": cat_key,
            "label": cat_label_map.get(cat_key, cat_key),
            "documents": docs,
        })

    return {
        "package": {
            "id": pkg.id,
            "name": pkg.name,
            "version": pkg.version,
            "compatible_genres": pkg.compatible_genres,
        },
        "categories": categories,
        "doc_count": len(doc_rows),
        "query_chains": manifest_query_chains,
    }

# ============================================================================
# 重新解析：用 embedding API 重新分类所有文档 + 同步事务重建库（D3）
# ============================================================================
@router.post("/{package_id}/reparse")
async def api_reparse_package(package_id: str):
    """重新解析包内文档分类 + 同步重建库条目（D3 全删全建 + 事务）"""
    import aiosqlite, yaml
    from database import get_db, PACKAGES_DIR
    from subculture.services.import_service import _infer_category
    from subculture.services.chroma_store import add_documents
    from subculture.services.embedding_service import check_available
    from subculture.services.library_sync_service import sync_library_on_reparse

    pkg = await svc_get_package(package_id)
    if not pkg:
        raise HTTPException(404, "包不存在")

    docs_dir = PACKAGES_DIR / pkg.slug / "docs"
    manifest_path = PACKAGES_DIR / pkg.slug / "manifest.yaml"

    reclassified = 0
    doc_upserts = []
    doc_data = []

    for md_file in sorted(docs_dir.glob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        new_cat = await _infer_category(md_file.name, content)
        doc_data.append((md_file.name, content, new_cat))
        doc_upserts.append((md_file.name, new_cat))

    # ── D3 同步事务：UPDATE documents + DELETE library + extract_library_inner ──
    updated_docs = 0
    deleted_items = 0
    created_items = 0
    async with get_db() as db:
        await db.execute("BEGIN")
        try:
            # 1. UPDATE documents.category（原逻辑）
            for fname, cat in doc_upserts:
                cursor = await db.execute(
                    "UPDATE documents SET category = ? WHERE package_id = ? AND file = ?",
                    (cat, package_id, fname))
                if cursor.rowcount > 0:
                    updated_docs += 1
                    reclassified += 1

            # 2. 删除该包 extract 产生的旧条目 + 重跑 extract（D3）
            sync_result = await sync_library_on_reparse(db, package_id)
            deleted_items = sync_result["deleted_items"]
            created_items = sync_result["created_items"]

            await db.execute("COMMIT")
        except Exception as e:
            await db.execute("ROLLBACK")
            logger.error("reparse 同步事务失败，已回滚: %s", e)
            raise HTTPException(status_code=500, detail="reparse 同步事务失败")

    if manifest_path.exists() and doc_data:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest_data = yaml.safe_load(f)
        entry_map = {e["file"]: e for e in manifest_data.get("docs", {}).get("entries", [])}
        for fname, content, cat in doc_data:
            if fname in entry_map:
                entry_map[fname]["category"] = cat
        _CATEGORY_LABELS = {
            "physics": "核心物理法则", "faction": "势力与宗门", "character": "角色设定",
            "economy": "经济体系", "geography": "地理生态", "technique": "功法技艺",
            "culture": "文化历史", "style": "文风规范", "meta": "元规则与索引",
        }
        inferred = sorted({cat for _, _, cat in doc_data})
        manifest_data["docs"]["categories"] = [
            {"key": k, "label": _CATEGORY_LABELS.get(k, k)} for k in inferred
        ]
        with open(manifest_path, "w", encoding="utf-8") as f:
            yaml.dump(manifest_data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    if await check_available():
        try:
            add_documents(
                package_id,
                ids=[fn for fn, _, _ in doc_data],
                documents=[c[:2000] for _, c, _ in doc_data],
                metadatas=[{"file": fn} for fn, _, _ in doc_data],
            )
        except Exception as e:
            logger.warning("reparse ChromaDB update failed: %s", e)

    # 三计数响应（D3）：updated_docs/deleted_items/created_items
    # 兼容旧前端：reclassified/total 保留
    return {
        "success": True,
        "reclassified": reclassified,
        "total": len(doc_upserts),
        "updated_docs": updated_docs,
        "deleted_items": deleted_items,
        "created_items": created_items,
    }


# 引擎预览：将包文档映射到写作引擎消费结构
# ============================================================================

DIMENSION_MAP = {
    "physics": ["physics"],
    "faction": ["faction"],
    "geography": ["geography"],
    "culture": ["culture"],
    "items": ["technique"],
    "rules": ["meta"],
    "economy": ["economy"],
    "background": ["meta"],
}

_ENGINE_CONSUMPTION_MAP: dict[str, list[tuple[str, str]]] = {
    "meta":      [("taboos", "T0"), ("world_info", "T2"), ("foreshadows", "T3"), ("review_rules", "T3")],
    "style":     [("taboos", "T0"), ("style_convention", "T0"), ("foreshadows", "T3"), ("review_rules", "T3")],
    "culture":   [("taboos", "T0"), ("world_info", "T2")],
    "physics":   [("taboos", "T0"), ("world_info", "T2")],
    "character": [("characters", "T1")],
    "faction":   [("characters", "T1"), ("world_info", "T2")],
    "technique": [("world_info", "T2")],
    "geography": [("world_info", "T2")],
    "economy":   [("world_info", "T2")],
    "plot":      [("foreshadows", "T3")],
    "storyline": [("foreshadows", "T3")],
}


def _compute_doc_engine_mapping(docs: list[dict]) -> dict[str, dict]:
    layer_order = {"T0": 0, "T1": 1, "T2": 2, "T3": 3}
    mapping: dict[str, dict] = {}
    for doc in docs:
        cat = doc.get("category", "meta")
        consumed_by: list[str] = []
        earliest_layer = "T3"
        for field, layer in _ENGINE_CONSUMPTION_MAP.get(cat, [("world_info", "T2")]):
            if field not in consumed_by:
                consumed_by.append(field)
            if layer_order.get(layer, 3) < layer_order.get(earliest_layer, 3):
                earliest_layer = layer
        mapping[doc["file"]] = {
            "consumed_by": consumed_by,
            "layer": earliest_layer,
        }
    return mapping


@router.get("/{package_id}/preview")
async def preview_mapping(package_id: str):
    """preview — 引擎消费结构预览，不读全文"""
    pkg = await svc_get_package(package_id)
    if not pkg:
        raise HTTPException(404, "package not found")

    docs = await list_docs(package_id)

    taboo_cats = {"meta", "style", "culture", "physics"}
    taboo_docs = [d for d in docs if d.get("category") in taboo_cats]
    taboo_count = len(taboo_docs)

    style_docs = [d for d in docs if d["category"] == "style"]
    style_keys = [d["title"] for d in style_docs if d.get("title")]

    char_cats = {"character", "faction"}
    char_docs = [d for d in docs if d.get("category") in char_cats]
    characters = [
        {"name": d.get("title", ""), "role": d.get("description", "")[:100]}
        for d in char_docs if d.get("title")
    ]

    world_cats = {"physics", "faction", "technique", "geography", "economy", "culture", "meta"}
    world_docs = [d for d in docs if d.get("category") in world_cats]

    cat_to_dims = {}
    for dim_key, cats in DIMENSION_MAP.items():
        for cat in cats:
            cat_to_dims.setdefault(cat, []).append(dim_key)

    dimensions = {}
    for d in world_docs:
        cat = d.get("category", "meta")
        for dim in cat_to_dims.get(cat, [cat]):
            if dim not in dimensions:
                dimensions[dim] = 0
            dimensions[dim] += 1

    foreshadow_kw = re.compile(r"(伏笔|foreshadow|埋设|埋伏|暗示|铺垫|伏线|回收伏笔|触发伏笔)", re.IGNORECASE)
    plot_cats = {"meta", "plot", "storyline", "style"}
    plot_docs = [d for d in docs if d.get("category") in plot_cats]
    foreshadow_count = sum(
        1 for d in plot_docs
        if foreshadow_kw.search(d.get("title", "") + " " + d.get("description", ""))
    )

    doc_engine_mapping = _compute_doc_engine_mapping(docs)

    return {
        "package_id": package_id,
        "package_name": pkg.name,
        "package_version": pkg.version,
        "preview": {
            "taboo_count": taboo_count,
            "style_keys": style_keys,
            "characters": characters,
            "character_count": len(characters),
            "dimensions": dimensions,
            "foreshadow_count": foreshadow_count,
            "doc_engine_mapping": doc_engine_mapping,
        },
    }

# ============================================================================
# Package → Novel 同步
# ============================================================================
@router.post("/{package_id}/sync-to-novel/{novel_id}")
async def api_sync_to_novel(package_id: str, novel_id: str):
    """将亚文化包的最新内容同步覆盖到已关联的 Novel"""
    import aiosqlite
    from database import get_db
    from engine.graph.subculture_importer import SubcultureWorldImporter

    # 验证包存在
    pkg = await svc_get_package(package_id)
    if not pkg:
        raise HTTPException(404, "包不存在")

    # 验证 Novel 存在且关联此包
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id, title, subculture_package_id FROM novels WHERE id = ?",
            (novel_id,))
    if not row:
        raise HTTPException(404, "Novel 不存在")
    if row[0][2] != package_id:
        raise HTTPException(400, f"Novel 未关联此包（当前关联: {row[0][2]}）")

    title = row[0][1]

    importer = SubcultureWorldImporter(novel_id=novel_id, package_id=package_id, title=title)
    result = await importer.import_to_novel()
    return result

