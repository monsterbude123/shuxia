"""亚文化包导入服务"""
import io
import json
import re
import shutil
import uuid
import zipfile
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiosqlite
import yaml

from subculture.models.subculture import SubcultureManifest, StoredPackage
from database import get_db, PACKAGES_DIR
from exceptions import PackageImportError, DuplicatePackageError

from subculture.services.embedding_service import classify_document, check_available
from subculture.services.chroma_store import add_documents

CATEGORY_KEYWORDS = {
    "physics": ["物理", "灵子", "能量", "灵场", "灵压", "定律", "公理", "修为", "境界", "灵能"],
    "faction": ["势力", "宗门", "家族", "商会", "正道", "魔道", "妖族"],
    "character": ["角色", "人物", "性格", "外貌", "技能", "Schema"],
    "economy": ["经济", "灵石", "丹药", "资源", "估价", "交易"],
    "geography": ["地图", "地理", "地形", "大陆", "区域", "玄黄界"],
    "technique": ["功法", "技能", "战斗", "百艺", "装备", "法器", "科技树", "突破", "修真体系", "修真生物学"],
    "culture": ["亚文化", "社会", "讽刺", "阶层", "穿越", "古籍", "引用"],
    "style": ["文风", "塑造原则", "叙事", "禁忌"],
    "meta": ["映射", "参考", "定义", "宪法", "底层", "索引", "能源形态"],
}



# === ZIP 安全常量 ===
MAX_ZIP_SIZE = 100 * 1024 * 1024       # 100 MB
MAX_EXTRACTED_SIZE = 500 * 1024 * 1024  # 500 MB
MAX_FILES = 5000

logger = logging.getLogger("shuxia.import")


async def _infer_category(filename: str, content: str) -> str:
    """推断文档分类 — embedding 优先，关键词兜底"""
    try:
        if await check_available():
            text = content[:2000] if content else filename
            return await classify_document(text)
    except Exception as e:
        import logging
        logging.getLogger("shuxia.import").warning("embedding 分类失败，降级关键词: %s", e)
    # 降级回关键词方案
    text = filename + " " + (content[:500] if content else "")
    scores = {}
    for cat_key, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scores[cat_key] = score
    if scores:
        return max(scores, key=scores.get)
    return "meta"


def _slugify(name: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", name)
    slug = re.sub(r"[-\s]+", "-", slug)
    return slug.strip("-").lower() or "untitled"



def _validate_zip_safety(zf: zipfile.ZipFile) -> None:
    """ZIP 安全检查：炸弹防护、路径穿越、软链接、加密检测。"""
    # 炸弹防护：解压后总大小
    total_uncompressed = sum(info.file_size for info in zf.infolist())
    if total_uncompressed > MAX_EXTRACTED_SIZE:
        raise PackageImportError(
            f"ZIP 解压后 {total_uncompressed / 1024 / 1024:.1f} MB 超出 {MAX_EXTRACTED_SIZE / 1024 / 1024:.0f} MB 限制"
        )
    # 文件数
    name_list = zf.namelist()
    if len(name_list) > MAX_FILES:
        raise PackageImportError(f"ZIP 包含 {len(name_list)} 文件，超出 {MAX_FILES} 限制")
    # 路径穿越 + 绝对路径
    for name in name_list:
        if name.startswith("/") or (len(name) > 2 and name[1] == ":"):
            raise PackageImportError(f"ZIP 包含绝对路径: {name}")
        if ".." in Path(name).parts:
            raise PackageImportError(f"ZIP 包含路径穿越: {name}")
    # 加密 ZIP 拒绝
    for info in zf.infolist():
        if info.flag_bits & 0x1:
            raise PackageImportError(f"不支持加密 ZIP（{info.filename} 已加密）")
    # 嵌套 ZIP 拒绝
    for name in name_list:
        if name.lower().endswith(".zip"):
            raise PackageImportError(f"不支持嵌套 ZIP: {name}")
    # 软链接 warning
    for info in zf.infolist():
        if (info.external_attr >> 16) & 0o120000 == 0o120000:
            logger.warning("跳过软链接: %s", info.filename)


async def _check_duplicate(name: str, version: str) -> Optional[str]:
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM packages WHERE name = ? AND version = ?", (name, version)
        )
        return row[0][0] if row else None


async def preview_import_from_zip(zip_data: bytes) -> dict:
    """预览 ZIP 导入（不存储）"""
    with zipfile.ZipFile(io.BytesIO(zip_data), "r") as zf:
        manifest_names = [n for n in zf.namelist() if n.endswith("manifest.yaml") or n == "manifest.yaml"]
        if not manifest_names:
            raise ValueError("ZIP 中未找到 manifest.yaml")
        manifest_content = zf.read(manifest_names[0]).decode("utf-8")
        manifest = SubcultureManifest.model_validate(yaml.safe_load(manifest_content))

        is_dup = await _check_duplicate(manifest.meta.name, manifest.meta.version)

        return {
            "name": manifest.meta.name,
            "version": manifest.meta.version,
            "description": manifest.meta.description,
            "entries_count": len(manifest.docs.entries),
            "is_duplicate": is_dup is not None,
            "existing_id": is_dup,
        }


async def import_from_zip(zip_data: bytes, *, force: bool = False) -> StoredPackage:
    """从 ZIP 导入亚文化包"""
    # 安全门禁：大小检查
    if len(zip_data) > MAX_ZIP_SIZE:
        raise PackageImportError(f"ZIP 大小 {len(zip_data) / 1024 / 1024:.1f} MB 超出 {MAX_ZIP_SIZE / 1024 / 1024:.0f} MB 限制")
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_data), "r")
    except zipfile.BadZipFile:
        raise PackageImportError("ZIP 文件已损坏，无法读取")
    with zf:
        names = zf.namelist()
        # 安全检查
        _validate_zip_safety(zf)
        manifest_names = [n for n in names if n.endswith("manifest.yaml") or n == "manifest.yaml"]
        if not manifest_names:
            raise PackageImportError("ZIP 中未找到 manifest.yaml")

        manifest_content = zf.read(manifest_names[0]).decode("utf-8")
        manifest = SubcultureManifest.model_validate(yaml.safe_load(manifest_content))

        # Check for duplicates; force mode deletes existing
        existing_id = await _check_duplicate(manifest.meta.name, manifest.meta.version)
        if existing_id:
            if not force:
                raise DuplicatePackageError(manifest.meta.name, manifest.meta.version)
            # Force mode: delete existing package first
            import shutil as _shutil
            old_slug = _slugify(manifest.meta.name)
            old_dir = PACKAGES_DIR / old_slug
            if old_dir.exists():
                _shutil.rmtree(str(old_dir), ignore_errors=True)
            async with get_db() as _db:
                await _db.execute("DELETE FROM packages WHERE name = ? AND version = ?",
                                  (manifest.meta.name, manifest.meta.version))
                await _db.execute("DELETE FROM documents WHERE package_id = ?", (existing_id,))
                await _db.execute("DELETE FROM categories WHERE package_id = ?", (existing_id,))
                await _db.execute("DELETE FROM query_chains WHERE package_id = ?", (existing_id,))
                await _db.commit()

        package_id = str(uuid.uuid4())[:8]
        slug = _slugify(manifest.meta.name)
        pkg_dir = PACKAGES_DIR / slug
        pkg_dir.mkdir(parents=True, exist_ok=True)

        try:
            with open(pkg_dir / "manifest.yaml", "w", encoding="utf-8") as f:
                f.write(manifest_content)

            docs_dir = pkg_dir / "docs"
            docs_dir.mkdir(exist_ok=True)

            # 收集文档内容用于向量化
            doc_contents: list[tuple[str, str]] = []  # [(file_name, content)]
            for entry in manifest.docs.entries:
                found = [n for n in names if n.endswith(entry.file) or n == entry.file]
                if found:
                    content = zf.read(found[0]).decode("utf-8", errors="replace")
                    dest = docs_dir / Path(entry.file).name
                    with open(dest, "w", encoding="utf-8") as f:
                        f.write(content)
                    entry.file = Path(entry.file).name
                    doc_contents.append((entry.file, content))

            # 向量化存储 → ChromaDB（仅在 embedding API 可用时执行，失败不影响导入）
            if doc_contents and await check_available():
                try:
                    add_documents(
                        package_id,
                        ids=[fn for fn, _ in doc_contents],
                        documents=[c[:2000] for _, c in doc_contents],
                        metadatas=[{"file": fn} for fn, _ in doc_contents],
                    )
                except Exception as e:
                    import logging
                    logging.getLogger("shuxia.import").warning(
                        "ChromaDB 向量化失败（将继续导入）: %s", e)

            async with get_db() as db:
                await db.execute(
                    """INSERT INTO packages (id, name, version, slug, author, description,
                       compatible_genres, entries_count, storage_path, import_time)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (package_id, manifest.meta.name, manifest.meta.version, slug,
                     manifest.meta.author or "", manifest.meta.description,
                     json.dumps(manifest.meta.compatible_genres),
                     len(manifest.docs.entries), str(pkg_dir.relative_to(Path(PACKAGES_DIR).parent)),
                     datetime.now().isoformat())
                )

                # Build content lookup from doc_contents
                content_map = {fn: ct for fn, ct in doc_contents}
                for entry in manifest.docs.entries:
                    doc_content = content_map.get(entry.file, "")
                    await db.execute(
                        """INSERT INTO documents (package_id, file, title, category, description, load_triggers, content)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (package_id, entry.file, entry.title, entry.category,
                         entry.description, json.dumps(entry.load_triggers), doc_content)
                    )

                for cat in manifest.docs.categories:
                    await db.execute(
                        "INSERT OR IGNORE INTO categories (package_id, key, label) VALUES (?, ?, ?)",
                        (package_id, cat.key, cat.label)
                    )

                for qc in manifest.docs.query_chains:
                    await db.execute(
                        "INSERT INTO query_chains (package_id, question, chain) VALUES (?, ?, ?)",
                        (package_id, qc.question, json.dumps(qc.chain))
                    )

                await db.commit()
        except Exception:
            # 导入中断时清理半成品目录
            import shutil
            shutil.rmtree(str(pkg_dir), ignore_errors=True)
            raise

    return StoredPackage(
        id=package_id, name=manifest.meta.name, version=manifest.meta.version,
        slug=slug, author=manifest.meta.author or "", description=manifest.meta.description,
        compatible_genres=manifest.meta.compatible_genres,
        entries_count=len(manifest.docs.entries),
        storage_path=str(pkg_dir.relative_to(Path(PACKAGES_DIR).parent)),
        import_time=datetime.now().isoformat()
    )


async def preview_import_from_folder(folder_path: str) -> dict:
    """预览文件夹导入"""
    p = Path(folder_path)
    if not p.exists():
        raise ValueError(f"文件夹不存在: {folder_path}")

    md_files = sorted(p.glob("*.md"))
    if not md_files and (p / "docs").is_dir():
        md_files = sorted((p / "docs").glob("*.md"))
    if not md_files:
        raise ValueError("文件夹中没有 .md 文件")

    return {
        "name": p.name,
        "version": "0.1.0",
        "description": f"从 {p.name} 导入的 {len(md_files)} 份文档",
        "entries_count": len(md_files),
        "is_duplicate": False,
        "existing_id": None,
    }


async def import_from_folder(folder_path: str, name: str = "", version: str = "0.1.0") -> StoredPackage:
    """从文件夹导入"""
    p = Path(folder_path)
    name = name or p.name
    slug = _slugify(name)
    package_id = str(uuid.uuid4())[:8]
    pkg_dir = PACKAGES_DIR / slug
    docs_dir = pkg_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    md_files = sorted(p.glob("*.md"))
    if not md_files and (p / "docs").is_dir():
        md_files = sorted((p / "docs").glob("*.md"))
    entries = []
    doc_texts: list[tuple[str, str]] = []  # [(file_name, content)]
    for md_file in md_files:
        content = md_file.read_text(encoding="utf-8")
        title = md_file.stem
        m = re.match(r"^#\s+(.+)$", content.strip(), re.MULTILINE)
        if m:
            title = m.group(1).strip()
        category = await _infer_category(md_file.name, content)
        dest_name = md_file.name
        shutil.copy2(md_file, docs_dir / dest_name)
        entries.append({
            "file": dest_name,
            "title": title,
            "category": category,
            "description": content[:100].strip().replace("\n", " "),
            "load_triggers": [],
            "content": content,
        })
        doc_texts.append((dest_name, content))

    # 根据推断出的分类自动生成 manifest categories，避免后续模型校验失败
    _CATEGORY_LABELS = {
        "physics": "核心物理法则", "faction": "势力与宗门", "character": "角色设定",
        "economy": "经济体系", "geography": "地理生态", "technique": "功法技艺",
        "culture": "文化历史", "style": "文风规范", "meta": "元规则与索引",
    }
    inferred_categories = sorted({e["category"] for e in entries if e["category"]})
    categories = [{"key": k, "label": _CATEGORY_LABELS.get(k, k)} for k in inferred_categories]

    # 向量化存储 → ChromaDB（仅在 embedding API 可用时执行，失败不影响导入）
    if doc_texts and await check_available():
        try:
            add_documents(
                package_id,
                ids=[fn for fn, _ in doc_texts],
                documents=[c[:2000] for _, c in doc_texts],
                metadatas=[{"file": fn} for fn, _ in doc_texts],
            )
        except Exception as e:
            import logging
            logging.getLogger("shuxia.import").warning(
                "ChromaDB 向量化失败（将继续导入）: %s", e)

    manifest_dict = {
        "meta": {
            "name": name,
            "version": version,
            "author": "",
            "description": f"从文件夹导入: {p.name}",
            "compatible_genres": [],
            "created_at": datetime.now().strftime("%Y-%m-%d"),
        },
        "docs": {
            "categories": categories,
            "entries": entries,
            "query_chains": [],
        },
    }

    with open(pkg_dir / "manifest.yaml", "w", encoding="utf-8") as f:
        yaml.dump(manifest_dict, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    async with get_db() as db:
        await db.execute(
            "INSERT INTO packages (id, name, version, slug, author, description, compatible_genres, entries_count, storage_path, import_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (package_id, name, version, slug, "", manifest_dict["meta"]["description"], "[]",
             len(entries), str(pkg_dir.relative_to(Path(PACKAGES_DIR).parent)), datetime.now().isoformat())
        )
        for entry in entries:
            await db.execute(
                "INSERT INTO documents (package_id, file, title, category, description, load_triggers, content) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (package_id, entry["file"], entry["title"], entry["category"], entry["description"], "[]", entry.get("content", ""))
            )
        await db.commit()

    return StoredPackage(
        id=package_id, name=name, version=version, slug=slug,
        description=manifest_dict["meta"]["description"], entries_count=len(entries),
        storage_path=str(pkg_dir.relative_to(Path(PACKAGES_DIR).parent)), import_time=datetime.now().isoformat()
    )

