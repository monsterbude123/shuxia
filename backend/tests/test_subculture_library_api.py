"""亚文化库 API 集成测试 — CRUD + extract（BE-INFRA-03 / BE-INFRA-04）

覆盖 /api/v1/subculture-library 全部端点，使用真实 SQLite + 真实包导入。
"""
import io
import zipfile

import pytest
import yaml


async def _import_sample_package(name: str = "LibTestPkg") -> str:
    """导入一个最小亚文化包，返回 package_id。"""
    from subculture.services.import_service import import_from_zip

    manifest = {
        "meta": {
            "name": name,
            "version": "1.0.0",
            "description": "library extract test",
        },
        "docs": {
            "categories": [
                {"key": "physics", "label": "物理法则"},
                {"key": "style", "label": "文风"},
                {"key": "culture", "label": "文化"},
            ],
            "entries": [
                {"file": "docs/physics.md", "title": "灵气定律", "category": "physics",
                 "load_triggers": ["灵气", "灵压"]},
                {"file": "docs/style.md", "title": "冷峻写实", "category": "style",
                 "load_triggers": ["叙述"]},
                {"file": "docs/culture.md", "title": "修真文明", "category": "culture",
                 "load_triggers": ["历史"]},
            ],
        },
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.yaml", yaml.dump(manifest, allow_unicode=True))
        zf.writestr("docs/physics.md", "# 灵气定律\n\n灵气总量守恒。\n")
        zf.writestr("docs/style.md", "# 冷峻写实\n\n冷静克制的叙述。\n")
        zf.writestr("docs/culture.md", "# 修真文明\n\n上古历史。\n")
    pkg = await import_from_zip(buf.getvalue())
    return pkg.id


@pytest.mark.asyncio
class TestSubcultureLibraryCRUD:
    """BE-INFRA-03: CRUD /api/v1/subculture-library"""

    async def test_list_empty(self, client):
        """空库返回 200 + 空列表"""
        resp = await client.get("/api/v1/subculture-library")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_create_and_get(self, client):
        """创建后能按 id 获取"""
        payload = {
            "type": "terminology",
            "name": "灵子",
            "content": {"entries": [{"key": "灵子", "value": "基本能量粒子"}]},
            "tags": ["修真", "能量"],
        }
        resp = await client.post("/api/v1/subculture-library", json=payload)
        assert resp.status_code == 201
        created = resp.json()
        assert created["type"] == "terminology"
        assert created["name"] == "灵子"
        assert created["tags"] == ["修真", "能量"]
        assert created["id"]
        item_id = created["id"]

        # GET 单个
        resp2 = await client.get(f"/api/v1/subculture-library/{item_id}")
        assert resp2.status_code == 200
        fetched = resp2.json()
        assert fetched["id"] == item_id
        assert fetched["name"] == "灵子"

    async def test_create_invalid_type_rejected(self, client):
        """无效 type 返回 400"""
        payload = {"type": "unknown_type", "name": "x"}
        resp = await client.post("/api/v1/subculture-library", json=payload)
        assert resp.status_code == 400

    async def test_list_with_type_filter(self, client):
        """type 过滤生效"""
        await client.post("/api/v1/subculture-library",
                          json={"type": "terminology", "name": "t1"})
        await client.post("/api/v1/subculture-library",
                          json={"type": "meme", "name": "m1"})

        resp = await client.get("/api/v1/subculture-library?type=terminology")
        assert resp.status_code == 200
        items = resp.json()["items"]
        assert len(items) == 1
        assert items[0]["type"] == "terminology"

    async def test_list_invalid_type_filter(self, client):
        """无效 type 过滤返回 400"""
        resp = await client.get("/api/v1/subculture-library?type=not_a_type")
        assert resp.status_code == 400

    async def test_get_not_found(self, client):
        """不存在的 id 返回 404"""
        resp = await client.get("/api/v1/subculture-library/nonexistent")
        assert resp.status_code == 404

    async def test_update(self, client):
        """PUT 部分更新"""
        resp = await client.post("/api/v1/subculture-library",
                                 json={"type": "style", "name": "原名"})
        item_id = resp.json()["id"]

        resp2 = await client.put(
            f"/api/v1/subculture-library/{item_id}",
            json={"name": "新名", "tags": ["updated"]},
        )
        assert resp2.status_code == 200
        updated = resp2.json()
        assert updated["name"] == "新名"
        assert updated["tags"] == ["updated"]
        assert updated["type"] == "style"  # 未传的字段保持不变

    async def test_update_not_found(self, client):
        """更新不存在的 id 返回 404"""
        resp = await client.put(
            "/api/v1/subculture-library/nonexistent",
            json={"name": "x"},
        )
        assert resp.status_code == 404

    async def test_update_invalid_type(self, client):
        """更新时传无效 type 返回 400"""
        resp = await client.post("/api/v1/subculture-library",
                                 json={"type": "meme", "name": "m"})
        item_id = resp.json()["id"]
        resp2 = await client.put(
            f"/api/v1/subculture-library/{item_id}",
            json={"type": "bad_type"},
        )
        assert resp2.status_code == 400

    async def test_delete(self, client):
        """删除后查不到"""
        resp = await client.post("/api/v1/subculture-library",
                                 json={"type": "reference", "name": "待删"})
        item_id = resp.json()["id"]

        resp2 = await client.delete(f"/api/v1/subculture-library/{item_id}")
        assert resp2.status_code == 204

        resp3 = await client.get(f"/api/v1/subculture-library/{item_id}")
        assert resp3.status_code == 404

    async def test_delete_not_found(self, client):
        """删除不存在的 id 返回 404"""
        resp = await client.delete("/api/v1/subculture-library/nonexistent")
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestSubcultureLibraryExtract:
    """BE-INFRA-04: POST /api/v1/subculture-library/extract"""

    async def test_extract_creates_library_items(self, client):
        """从包提取后，库中出现对应条目"""
        pkg_id = await _import_sample_package()

        resp = await client.post(
            "/api/v1/subculture-library/extract",
            json={"package_id": pkg_id},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["package_id"] == pkg_id
        assert data["created_count"] > 0
        assert len(data["extracted"]) > 0
        # 每个提取项有 type/name
        for item in data["extracted"]:
            assert "type" in item
            assert "name" in item
            assert item["type"] in {"terminology", "meme", "style", "reference", "preference"}

        # 库中确实有这些条目，且 source_package_id 指向该包
        resp2 = await client.get("/api/v1/subculture-library")
        items = resp2.json()["items"]
        assert len(items) >= data["created_count"]
        for it in items:
            if it.get("source_package_id") == pkg_id:
                assert it["type"] in {"terminology", "meme", "style", "reference", "preference"}
                assert it["name"]

    async def test_extract_package_not_found(self, client):
        """不存在的包返回 404"""
        resp = await client.post(
            "/api/v1/subculture-library/extract",
            json={"package_id": "nonexistent_pkg"},
        )
        assert resp.status_code == 404

    async def test_extract_idempotent(self, client):
        """重复提取不产生重复条目（按 name+type+source_package_id 去重）"""
        pkg_id = await _import_sample_package("IdempotentPkg")

        resp1 = await client.post(
            "/api/v1/subculture-library/extract",
            json={"package_id": pkg_id},
        )
        assert resp1.status_code == 200
        count1 = resp1.json()["created_count"]

        resp2 = await client.post(
            "/api/v1/subculture-library/extract",
            json={"package_id": pkg_id},
        )
        assert resp2.status_code == 200
        count2 = resp2.json()["created_count"]

        # 第二次不应再创建新条目
        assert count2 == 0
        assert count1 > 0
