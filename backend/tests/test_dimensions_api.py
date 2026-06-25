"""Dimensions API 测试 — CRUD 操作"""

import pytest


@pytest.mark.asyncio
class TestDimensionsAPI:
    """维度管理 API 集成测试"""

    async def test_list_dimensions_empty(self, client):
        """对不存在 package 返回 200 + 空列表"""
        resp = await client.get("/api/packages/nonexistent/dimensions")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["dimensions"] == []

    async def test_create_and_list_dimension(self, client):
        """创建后能列出"""
        # 先创建一个 package 用于测试
        import json
        import aiosqlite
        from database import get_db
        # 需要先创建一个 package
        from subculture.services.import_service import import_from_zip
        import io, zipfile, yaml

        manifest = {
            "meta": {
                "name": "TestDimPkg",
                "version": "1.0.0",
                "description": "dim test",
            },
            "docs": {
                "categories": [{"key": "physics", "label": "Physics"}],
                "entries": [
                    {"file": "docs/x.md", "title": "X", "category": "physics"}
                ],
            },
        }
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.yaml", yaml.dump(manifest, allow_unicode=True))
            zf.writestr("docs/x.md", "# X\n\ncontent\n")
        zip_data = buf.getvalue()
        pkg = await import_from_zip(zip_data)
        pkg_id = pkg.id

        # 创建维度
        payload = {"key": "test_dim", "label": "测试维度", "category": "physics", "description": "desc"}
        resp = await client.post(f"/api/packages/{pkg_id}/dimensions", json=payload)
        assert resp.status_code == 201
        created = resp.json()
        assert created["key"] == "test_dim"
        assert created["label"] == "测试维度"
        dim_id = created["id"]

        # 列出
        resp2 = await client.get(f"/api/packages/{pkg_id}/dimensions")
        assert resp2.status_code == 200
        data = resp2.json()
        assert data["total"] == 1
        assert data["dimensions"][0]["key"] == "test_dim"

        # 清理
        async with get_db() as db:
            await db.execute("DELETE FROM dimensions WHERE id = ?", (dim_id,))
            await db.execute("DELETE FROM packages WHERE id = ?", (pkg_id,))
            await db.commit()

    async def test_update_dimension(self, client):
        """能更新维度"""
        import io, zipfile, yaml
        from subculture.services.import_service import import_from_zip
        import aiosqlite
        from database import get_db
        manifest = {
            "meta": {"name": "UpdateDimPkg", "version": "1.0.0", "description": "update dim test"},
            "docs": {
                "categories": [{"key": "physics", "label": "Physics"}],
                "entries": [{"file": "docs/x.md", "title": "X", "category": "physics"}],
            },
        }
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.yaml", yaml.dump(manifest, allow_unicode=True))
            zf.writestr("docs/x.md", "# X\n\ncontent\n")
        pkg = await import_from_zip(buf.getvalue())
        pkg_id = pkg.id

        # 创建
        payload = {"key": "upd_dim", "label": "原始", "category": "", "description": ""}
        resp = await client.post(f"/api/packages/{pkg_id}/dimensions", json=payload)
        dim_id = resp.json()["id"]

        # 更新
        upd = {"key": "upd_dim_new", "label": "更新后"}
        resp2 = await client.put(f"/api/packages/{pkg_id}/dimensions/{dim_id}", json=upd)
        assert resp2.status_code == 200
        data = resp2.json()
        assert data["key"] == "upd_dim_new"
        assert data["label"] == "更新后"

        # 清理
        async with get_db() as db:
            await db.execute("DELETE FROM dimensions WHERE id = ?", (dim_id,))
            await db.execute("DELETE FROM packages WHERE id = ?", (pkg_id,))
            await db.commit()

    async def test_delete_dimension(self, client):
        """删除后查不到"""
        import io, zipfile, yaml
        from subculture.services.import_service import import_from_zip

        manifest = {
            "meta": {"name": "DelDimPkg", "version": "1.0.0", "description": "delete dim test"},
            "docs": {
                "categories": [{"key": "physics", "label": "Physics"}],
                "entries": [{"file": "docs/x.md", "title": "X", "category": "physics"}],
            },
        }
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.yaml", yaml.dump(manifest, allow_unicode=True))
            zf.writestr("docs/x.md", "# X\n\ncontent\n")
        pkg = await import_from_zip(buf.getvalue())
        pkg_id = pkg.id

        # 创建
        payload = {"key": "del_dim", "label": "待删除"}
        resp = await client.post(f"/api/packages/{pkg_id}/dimensions", json=payload)
        dim_id = resp.json()["id"]

        # 删除
        resp2 = await client.delete(f"/api/packages/{pkg_id}/dimensions/{dim_id}")
        assert resp2.status_code == 204

        # 确认查不到
        resp3 = await client.get(f"/api/packages/{pkg_id}/dimensions")
        assert resp3.status_code == 200
        data = resp3.json()
        assert data["total"] == 0

        # 清理 package
        import aiosqlite
        from database import get_db
        async with get_db() as db:
            await db.execute("DELETE FROM packages WHERE id = ?", (pkg_id,))
            await db.commit()