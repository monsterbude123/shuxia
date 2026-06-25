"""文档查看 API 路由"""
from fastapi import APIRouter, HTTPException, Query
from subculture.services.document_service import list_docs, get_doc_content, search_docs, PACKAGES_DIR
from subculture.models.schemas import PatchDocRequest

router = APIRouter(prefix="/api/packages", tags=["documents"])


@router.get("/{package_id}/docs")
async def api_list_docs(package_id: str):
    docs = await list_docs(package_id)
    return {"package_id": package_id, "total": len(docs), "docs": docs}


@router.get("/{package_id}/docs/search")
async def api_search_docs(
    package_id: str,
    q: str = Query(..., description="搜索关键词", min_length=1)
):
    results = await search_docs(package_id, q)
    return {"package_id": package_id, "query": q, "total": len(results), "results": results}





@router.post("/{package_id}/docs", status_code=201)
async def api_create_doc(package_id: str, req: PatchDocRequest):
    """创建新文档"""
    import aiosqlite, json, logging
    from database import get_db
    from subculture.services.embedding_service import check_available
    from subculture.services.chroma_store import upsert_documents
    logger = logging.getLogger("shuxia.documents")

    file_name = req.file or "new-doc.md"
    title = req.title or file_name.replace(".md", "")
    content = req.content or ""
    category = req.category or "meta"
    triggers = req.load_triggers or []

    async with get_db() as db:
        existing = await db.execute_fetchall(
            "SELECT id FROM documents WHERE package_id = ? AND file = ?",
            (package_id, file_name))
        if existing:
            raise HTTPException(status_code=409, detail=f"文档 {file_name} 已存在")

        pkg_rows = await db.execute_fetchall("SELECT slug FROM packages WHERE id = ?", (package_id,))
        if not pkg_rows:
            raise HTTPException(status_code=404, detail="包不存在")
        slug = pkg_rows[0][0]

        await db.execute(
            "INSERT INTO documents (package_id, file, title, category, description, load_triggers, content) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (package_id, file_name, title, category, content[:100].replace("\n", " "), json.dumps(triggers), content))
        await db.commit()

    doc_path = PACKAGES_DIR / slug / "docs" / file_name
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(content, encoding="utf-8")

    manifest_path = PACKAGES_DIR / slug / "manifest.yaml"
    if manifest_path.exists():
        import yaml
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest_data = yaml.safe_load(f)
        if "docs" not in manifest_data:
            manifest_data["docs"] = {"categories": [], "entries": [], "query_chains": []}
        manifest_data["docs"]["entries"].append({
            "file": file_name, "title": title, "category": category,
            "description": content[:100].replace("\n", " "), "load_triggers": triggers,
        })
        with open(manifest_path, "w", encoding="utf-8") as f:
            yaml.dump(manifest_data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    if content and await check_available():
        try:
            upsert_documents(package_id, ids=[file_name], documents=[content[:2000]], metadatas=[{"file": file_name}])
        except Exception as e:
            logger.warning("Create doc ChromaDB upsert failed: %s", e)

    async with get_db() as db:
        await db.execute(
            "UPDATE packages SET entries_count = (SELECT COUNT(*) FROM documents WHERE package_id = ?) WHERE id = ?",
            (package_id, package_id))
        await db.commit()

    return {"success": True, "file": file_name, "title": title}

@router.patch("/{package_id}/docs/{file_name:path}")
async def api_patch_doc(package_id: str, file_name: str, req: PatchDocRequest):
    """编辑文档内容/分类/触发词"""
    import aiosqlite, json
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM documents WHERE package_id = ? AND file = ?",
            (package_id, file_name))
        if not row:
            raise HTTPException(status_code=404, detail="文档不存在")
        updates = {}
        if req.content is not None: updates["content"] = req.content
        if req.category is not None: updates["category"] = req.category
        if req.load_triggers is not None: updates["load_triggers"] = json.dumps(req.load_triggers, ensure_ascii=False)
        if not updates:
            return {"success": False, "error": "没有可更新的字段"}
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        vals = list(updates.values()) + [package_id, file_name]
        await db.execute(f"UPDATE documents SET {set_clause} WHERE package_id = ? AND file = ?", vals)
        await db.commit()
        # 获取 slug 用于写磁盘文件
        pkg_rows = await db.execute_fetchall("SELECT slug FROM packages WHERE id = ?", (package_id,))
    if req.content is not None and pkg_rows:
        slug = pkg_rows[0][0]
        doc_path = PACKAGES_DIR / slug / "docs" / file_name
        doc_path.parent.mkdir(parents=True, exist_ok=True)
        doc_path.write_text(req.content, encoding="utf-8")
    return {"success": True, "file": file_name}


@router.get("/{package_id}/docs/{file_name:path}")
async def api_get_doc(package_id: str, file_name: str):
    doc = await get_doc_content(package_id, file_name)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc

@router.delete("/{package_id}/docs/{file_name:path}")
async def api_delete_doc(package_id: str, file_name: str):
    """删除文档"""
    import aiosqlite, json, logging
    from database import get_db
    from subculture.services.chroma_store import delete_document
    logger = logging.getLogger("shuxia.documents")

    async with get_db() as db:
        doc_row = await db.execute_fetchall(
            "SELECT id FROM documents WHERE package_id = ? AND file = ?",
            (package_id, file_name))
        if not doc_row:
            raise HTTPException(status_code=404, detail="文档不存在")

        pkg_rows = await db.execute_fetchall("SELECT slug FROM packages WHERE id = ?", (package_id,))
        if not pkg_rows:
            raise HTTPException(status_code=404, detail="包不存在")
        slug = pkg_rows[0][0]

        await db.execute("DELETE FROM documents WHERE package_id = ? AND file = ?", (package_id, file_name))
        await db.execute(
            "UPDATE packages SET entries_count = (SELECT COUNT(*) FROM documents WHERE package_id = ?) WHERE id = ?",
            (package_id, package_id))
        await db.commit()

    # Filesystem cleanup
    doc_path = PACKAGES_DIR / slug / "docs" / file_name
    if doc_path.exists():
        doc_path.unlink()

    # ChromaDB cleanup
    delete_document(package_id, file_name)

    # Update manifest.yaml
    manifest_path = PACKAGES_DIR / slug / "manifest.yaml"
    if manifest_path.exists():
        import yaml
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest_data = yaml.safe_load(f)
        if "docs" in manifest_data and "entries" in manifest_data["docs"]:
            manifest_data["docs"]["entries"] = [
                e for e in manifest_data["docs"]["entries"]
                if e.get("file") != file_name
            ]
        with open(manifest_path, "w", encoding="utf-8") as f:
            yaml.dump(manifest_data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return {"success": True, "message": f"已删除 {file_name}"}
