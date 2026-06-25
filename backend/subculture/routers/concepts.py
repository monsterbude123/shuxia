"""概念注册表 CRUD API — 基于 YAML 文件存储"""
import logging
from pathlib import Path
from typing import Optional

import aiosqlite
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from database import get_db, PACKAGES_DIR
from subculture.models.concept_registry import (
    ConceptEntry,
    ConceptRegistry,
    ConceptCategory,
)

logger = logging.getLogger("shuxia.concepts")

router = APIRouter(prefix="/api/packages", tags=["概念注册表"])


class CreateConceptRequest(BaseModel):
    name: str
    provenance: str
    category: ConceptCategory
    canonical: str
    defined_in: str
    keywords: list[str] = []
    deprecated_aliases: list[str] = []
    related: list[str] = []


class UpdateConceptRequest(BaseModel):
    provenance: Optional[str] = None
    category: Optional[ConceptCategory] = None
    canonical: Optional[str] = None
    defined_in: Optional[str] = None
    keywords: Optional[list[str]] = None
    deprecated_aliases: Optional[list[str]] = None
    related: Optional[list[str]] = None


async def _get_slug(package_id: str) -> str:
    """查询包 slug"""
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT slug FROM packages WHERE id = ?", (package_id,)
        )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Package {package_id} 不存在")
    return rows[0]["slug"]


def _load_registry(slug: str) -> ConceptRegistry:
    """加载概念注册表"""
    path = PACKAGES_DIR / slug / "concepts.yaml"
    return ConceptRegistry.from_yaml(path)


def _save_registry(registry: ConceptRegistry, slug: str) -> None:
    """保存概念注册表"""
    path = PACKAGES_DIR / slug / "concepts.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    registry.to_yaml(path)


@router.get("/{package_id}/concepts")
async def list_concepts(package_id: str):
    """列出所有注册概念"""
    slug = await _get_slug(package_id)
    registry = _load_registry(slug)
    items = {}
    for name, entry in registry.concepts.items():
        items[name] = {
            "name": name,
            "provenance": entry.provenance,
            "category": entry.category.value if isinstance(entry.category, ConceptCategory) else entry.category,
            "canonical": entry.canonical,
            "defined_in": entry.defined_in,
            "keywords": entry.keywords,
            "deprecated_aliases": entry.deprecated_aliases,
            "related": entry.related,
        }
    return {"total": len(items), "concepts": items}


@router.get("/{package_id}/concepts/search")
async def search_concepts(package_id: str, q: str = ""):
    """按 keywords + canonical 搜索概念"""
    slug = await _get_slug(package_id)
    registry = _load_registry(slug)
    if not q:
        return {"total": 0, "concepts": {}}
    results = registry.search(q)
    items = {}
    for name, entry in results.items():
        items[name] = {
            "name": name,
            "provenance": entry.provenance,
            "category": entry.category.value if isinstance(entry.category, ConceptCategory) else entry.category,
            "canonical": entry.canonical,
            "defined_in": entry.defined_in,
            "keywords": entry.keywords,
            "deprecated_aliases": entry.deprecated_aliases,
            "related": entry.related,
        }
    return {"total": len(items), "concepts": items}


@router.get("/{package_id}/concepts/{name}")
async def get_concept(package_id: str, name: str):
    """获取单个概念"""
    slug = await _get_slug(package_id)
    registry = _load_registry(slug)
    entry = registry.get(name)
    if not entry:
        raise HTTPException(status_code=404, detail=f"概念 '{name}' 不存在")
    return {
        "name": name,
        "provenance": entry.provenance,
        "category": entry.category.value if isinstance(entry.category, ConceptCategory) else entry.category,
        "canonical": entry.canonical,
        "defined_in": entry.defined_in,
        "keywords": entry.keywords,
        "deprecated_aliases": entry.deprecated_aliases,
        "related": entry.related,
    }


@router.post("/{package_id}/concepts", status_code=201)
async def create_concept(package_id: str, req: CreateConceptRequest):
    """创建新概念"""
    slug = await _get_slug(package_id)
    registry = _load_registry(slug)
    if req.name in registry.concepts:
        raise HTTPException(status_code=409, detail=f"概念 ''{req.name}'' 已存在")
    entry = ConceptEntry(
        provenance=req.provenance,
        category=req.category,
        canonical=req.canonical,
        defined_in=req.defined_in,
        keywords=req.keywords,
        deprecated_aliases=req.deprecated_aliases,
        related=req.related,
    )
    registry.add(req.name, entry)
    _save_registry(registry, slug)
    return {"success": True, "name": req.name}


@router.put("/{package_id}/concepts/{name}")
async def update_concept(package_id: str, name: str, req: UpdateConceptRequest):
    """更新概念 — author_seed 类型不允许修改 canonical/defined_in"""
    slug = await _get_slug(package_id)
    registry = _load_registry(slug)
    existing = registry.get(name)
    if not existing:
        raise HTTPException(status_code=404, detail=f"概念 '{name}' 不存在")

    is_author_seed = existing.provenance == "author_seed"
    if is_author_seed:
        if req.canonical is not None or req.defined_in is not None:
            raise HTTPException(
                status_code=403,
                detail="author_seed 类型概念不可修改 canonical/defined_in 字段（BR-010）",
            )

    update_data = {}
    if req.provenance is not None:
        update_data["provenance"] = req.provenance
    if req.category is not None:
        update_data["category"] = req.category
    if req.canonical is not None:
        update_data["canonical"] = req.canonical
    if req.defined_in is not None:
        update_data["defined_in"] = req.defined_in
    if req.keywords is not None:
        update_data["keywords"] = req.keywords
    if req.deprecated_aliases is not None:
        update_data["deprecated_aliases"] = req.deprecated_aliases
    if req.related is not None:
        update_data["related"] = req.related

    updated = existing.model_copy(update=update_data)
    registry.add(name, updated)
    _save_registry(registry, slug)
    return {"success": True, "name": name}


@router.delete("/{package_id}/concepts/{name}")
async def delete_concept(package_id: str, name: str):
    """删除概念"""
    slug = await _get_slug(package_id)
    registry = _load_registry(slug)
    if not registry.remove(name):
        raise HTTPException(status_code=404, detail=f"概念 '{name}' 不存在")
    _save_registry(registry, slug)
    return {"success": True, "name": name}
