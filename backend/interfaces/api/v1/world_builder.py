"""世界构建器 API — 从零创建亚文化包"""

import io
import uuid
import zipfile
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database import get_db, PACKAGES_DIR

logger = logging.getLogger("shuxia.world_builder")
router = APIRouter(prefix="/api/world-builder", tags=["世界构建器"])


# ═══════════════════════════════════════════
# 请求模型
# ═══════════════════════════════════════════

class AxiomItem(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = ""
    allows: str = ""
    forbids: str = ""
    severity: str = "hard"

class ConstantItem(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = ""
    value: str = ""
    unit: str = ""
    description: str = ""

class FactionItem(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = ""
    type: str = ""
    territory: str = ""
    member_count: str = ""
    description: str = ""

class CharacterSeed(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = ""
    role: str = ""
    allowed_methods: str = ""
    forbidden_methods: str = ""
    traits: str = ""

class WorldBuilderExport(BaseModel):
    name: str = Field(..., description="世界名称")
    author: str = ""
    axioms: list[AxiomItem] = Field(default_factory=list)
    constants: list[ConstantItem] = Field(default_factory=list)
    factions: list[FactionItem] = Field(default_factory=list)
    characters: list[CharacterSeed] = Field(default_factory=list)


# ═══════════════════════════════════════════
# 导出
# ═══════════════════════════════════════════

@router.post("/export")
async def export_world(req: WorldBuilderExport):
    """接收前端的公理/常量/势力/角色数据，生成 manifest.yaml + docs/*.md + ZIP"""
    slug = req.name.strip().replace(" ", "-").lower() or "world"
    now = datetime.now().strftime("%Y-%m-%d")
    entries = []

    def add_doc(filename: str, title: str, category: str, desc: str, content: str):
        entries.append({
            "file": filename,
            "title": title,
            "category": category,
            "description": desc,
            "load_triggers": [],
        })

    # 宪法公理
    if req.axioms:
        lines = ["# 宪法公理", ""]
        for i, a in enumerate(req.axioms, 1):
            lines.append(f"## {i}. {a.name}")
            lines.append(f"- **允许**: {a.allows}")
            lines.append(f"- **禁止**: {a.forbids}")
            lines.append(f"- **严重性**: {a.severity}")
            lines.append("")
        content = "\n".join(lines)
        add_doc("01_宪法公理.md", "宪法公理", "physics",
                f"# 宪法公理\n{req.axioms[0].name} 等 {len(req.axioms)} 条公理", content)

    # 物理常量
    if req.constants:
        lines = ["# 物理常量", ""]
        lines.append("| 常量名 | 值 | 单位 | 说明 |")
        lines.append("|--------|-----|------|------|")
        for c in req.constants:
            lines.append(f"| {c.name} | {c.value} | {c.unit} | {c.description} |")
        content = "\n".join(lines)
        add_doc("02_物理常量.md", "物理常量", "physics",
                f"# 物理常量\n{len(req.constants)} 项常量", content)

    # 势力版图
    if req.factions:
        lines = ["# 势力版图", ""]
        for f in req.factions:
            lines.append(f"## {f.name}")
            lines.append(f"- **类型**: {f.type}")
            lines.append(f"- **领地**: {f.territory}")
            lines.append(f"- **成员数**: {f.member_count}")
            lines.append(f"- **描述**: {f.description}")
            lines.append("")
        content = "\n".join(lines)
        add_doc("03_势力版图.md", "势力版图", "faction",
                f"# 势力版图\n{len(req.factions)} 个势力", content)

    # 角色种子
    if req.characters:
        lines = ["# 角色种子", ""]
        for ch in req.characters:
            lines.append(f"## {ch.name}")
            lines.append(f"- **身份**: {ch.role}")
            lines.append(f"- **允许手段**: {ch.allowed_methods}")
            lines.append(f"- **禁止手段**: {ch.forbidden_methods}")
            lines.append(f"- **性格标签**: {ch.traits}")
            lines.append("")
        content = "\n".join(lines)
        add_doc("04_角色种子.md", "角色种子", "physics",
                f"# 角色种子\n{len(req.characters)} 个角色", content)

    manifest = {
        "meta": {
            "name": req.name,
            "version": "1.0",
            "author": req.author or "",
            "description": f"由 WorldBuilder 创建的亚文化包 — {req.name}",
            "compatible_genres": [],
            "created_at": now,
        },
        "docs": {
            "categories": [
                {"key": "physics", "label": "核心物理法则"},
                {"key": "faction", "label": "势力与宗门"},
                {"key": "economy", "label": "经济体系"},
                {"key": "style", "label": "文风规范"},
            ],
            "entries": entries,
        },
        "query_chains": [],
    }

    pkg_id = uuid.uuid4().hex[:12]
    pkg_dir = PACKAGES_DIR / slug
    pkg_dir.mkdir(parents=True, exist_ok=True)

    # 写 manifest
    with open(pkg_dir / "manifest.yaml", "w", encoding="utf-8") as f:
        yaml.dump(manifest, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    # 写 docs
    docs_dir = pkg_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        (docs_dir / entry["file"]).write_text(
            _doc_body(entry["file"], entry["title"], entry["description"]),
            encoding="utf-8",
        )

    # ZIP
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.yaml", yaml.dump(manifest, allow_unicode=True, default_flow_style=False, sort_keys=False))
        zf.writestr("README.md", _readme(req.name, entries))
        for entry in entries:
            zf.writestr(f"docs/{entry['file']}", _doc_body(entry["file"], entry["title"], entry["description"]))

    # 写入 DB packages 表
    import aiosqlite
    async with get_db() as db:
        await db.execute(
            "INSERT OR REPLACE INTO packages (id, name, version, slug, author, description, compatible_genres, entries_count, storage_path, import_time) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (pkg_id, req.name, "1.0", slug, req.author or "",
             f"WorldBuilder 创建 — {req.name}", "[]",
             len(entries), str(pkg_dir), now),
        )
        await db.commit()

    from fastapi.responses import Response
    return Response(
        content=buffer.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{slug}.zip"',
            "X-Package-Id": pkg_id,
        },
    )


def _readme(name: str, entries: list) -> str:
    lines = [f"# {name} — 亚文化包", "", f"由 WorldBuilder 创建。包含 {len(entries)} 篇文档。", ""]
    for e in entries:
        lines.append(f"- [{e['title']}](docs/{e['file']})")
    return "\n".join(lines) + "\n"


def _doc_body(filename: str, title: str, desc: str) -> str:
    return f"# {title}\n\n{desc}\n"
