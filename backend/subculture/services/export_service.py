"""亚文化包导出服务"""
import io
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiosqlite
import yaml

from database import get_db, PACKAGES_DIR


async def export_package_zip(package_id: str) -> Optional[bytes]:
    """导出包为 PlotPilot 兼容的 .zip"""
    async with get_db() as db:
        pkg_row = await db.execute_fetchall(
            "SELECT * FROM packages WHERE id = ?", (package_id,)
        )
        if not pkg_row:
            return None
        pkg = pkg_row[0]

    pkg_dir = PACKAGES_DIR / pkg["slug"]
    manifest_path = pkg_dir / "manifest.yaml"
    if not manifest_path.exists():
        return None

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest_data = yaml.safe_load(f)

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "manifest.yaml",
            yaml.dump(manifest_data, allow_unicode=True, default_flow_style=False, sort_keys=False),
        )

        readme = _generate_readme(pkg, manifest_data)
        zf.writestr("README.md", readme)

        docs_dir = pkg_dir / "docs"
        if docs_dir.exists():
            for doc_file in sorted(docs_dir.glob("*.md")):
                zf.write(doc_file, f"docs/{doc_file.name}")

    return buffer.getvalue()


def _generate_readme(pkg, manifest: dict) -> str:
    meta = manifest.get("meta", {})
    entries = manifest.get("docs", {}).get("entries", [])
    lines = [
        f"# {meta.get('name', pkg['name'])} — 亚文化包",
        "",
        f"- **版本**: {meta.get('version', pkg['version'])}",
        f"- **作者**: {meta.get('author', pkg['author'] or '')}",
        f"- **导出时间**: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        meta.get("description", pkg["description"]),
        "",
        "## 文档清单",
        "",
    ]
    for e in entries:
        lines.append(
            f"- [{e.get('title', e.get('file', ''))}](docs/{e.get('file', '')}) — {e.get('description', '')}"
        )
    lines.extend(["", "## 使用说明", "", "由 书侠 (ShuXia) 导出。兼容 PlotPilot 亚文化包格式。"])
    return "\n".join(lines) + "\n"
