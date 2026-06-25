"""亚文化包管理服务"""
import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import aiosqlite

from subculture.models.subculture import StoredPackage, SubcultureManifest
from database import DATA_DIR, get_db
from subculture.services.chroma_store import delete_package as chroma_delete


PACKAGES_DIR = DATA_DIR / "packages"


async def list_packages(sort_by: str = "import_time", search: str = "") -> List[StoredPackage]:
    """列出所有已导入的亚文化包"""
    order_map = {"name": "name", "version": "version", "import_time": "import_time DESC"}
    order = order_map.get(sort_by, "import_time DESC")
    
    async with get_db() as db:
        if search:
            rows = await db.execute_fetchall(
                f"SELECT * FROM packages WHERE name LIKE ? OR description LIKE ? ORDER BY {order}",
                (f"%{search}%", f"%{search}%")
            )
        else:
            rows = await db.execute_fetchall(f"SELECT * FROM packages ORDER BY {order}")
    
    return [_row_to_package(r) for r in rows]


async def get_package(package_id: str) -> Optional[StoredPackage]:
    """获取单个包"""
    async with get_db() as db:
        row = await db.execute_fetchall("SELECT * FROM packages WHERE id = ?", (package_id,))
    return _row_to_package(row[0]) if row else None


async def get_package_manifest(package_id: str) -> Optional[SubcultureManifest]:
    """从存储重建 manifest"""
    import yaml
    pkg = await get_package(package_id)
    if not pkg:
        return None
    
    manifest_path = PACKAGES_DIR / pkg.slug / "manifest.yaml"
    if not manifest_path.exists():
        return None
    
    with open(manifest_path, "r", encoding="utf-8") as f:
        return SubcultureManifest.model_validate(yaml.safe_load(f))


async def get_package_docs(package_id: str) -> List[dict]:
    """获取包的文档列表"""
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT file, title, category, description, load_triggers FROM documents WHERE package_id = ? ORDER BY file",
            (package_id,)
        )
    return [{"file": r["file"], "title": r["title"], "category": r["category"],
             "description": r["description"], "load_triggers": json.loads(r["load_triggers"] or "[]")} for r in rows]


async def delete_package(package_id: str) -> bool:
    """删除包（数据库 + 文件系统）"""
    async with get_db() as db:
        row = await db.execute_fetchall("SELECT slug FROM packages WHERE id = ?", (package_id,))
        if not row:
            return False
        slug = row[0][0]
        await db.execute("DELETE FROM packages WHERE id = ?", (package_id,))
        await db.commit()
    
    # 删除文件系统目录
    pkg_dir = PACKAGES_DIR / slug
    if pkg_dir.exists():
        shutil.rmtree(pkg_dir)
    # 清理 ChromaDB 向量
    chroma_delete(package_id)
    return True


async def update_package_meta(package_id: str, name: str = "", version: str = "", 
                                author: str = "", description: str = "") -> Optional[StoredPackage]:
    """更新包元数据"""
    fields = []
    values = []
    for key, val in [("name", name), ("version", version), ("author", author), ("description", description)]:
        if val:
            fields.append(f"{key} = ?")
            values.append(val)
    if not fields:
        return await get_package(package_id)
    
    values.append(package_id)
    async with get_db() as db:
        await db.execute(f"UPDATE packages SET {', '.join(fields)} WHERE id = ?", values)
        await db.commit()
    return await get_package(package_id)


def _row_to_package(row) -> StoredPackage:
    return StoredPackage(
        id=row["id"],
        name=row["name"],
        version=row["version"],
        slug=row["slug"],
        author=row["author"] or "",
        description=row["description"] or "",
        compatible_genres=json.loads(row["compatible_genres"] or "[]"),
        entries_count=row["entries_count"],
        storage_path=row["storage_path"],
        import_time=row["import_time"],
    )
