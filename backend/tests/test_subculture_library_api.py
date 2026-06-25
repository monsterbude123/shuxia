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

    async def test_extract_library_writes_table_level_source_doc_file(self, client):
        """D2: extract 后 subculture_library.source_doc_file = docs[0].file（表级）"""
        from database import get_db

        pkg_id = await _import_sample_package("SourceDocTablePkg")

        resp = await client.post(
            "/api/v1/subculture-library/extract",
            json={"package_id": pkg_id},
        )
        assert resp.status_code == 200
        assert resp.json()["created_count"] > 0

        # 查询 documents 表，按 file 排序，每个分类的首文件
        async with get_db() as db:
            doc_rows = await db.execute_fetchall(
                "SELECT file, category FROM documents WHERE package_id = ? ORDER BY file",
                (pkg_id,),
            )
            # 按 category 分组取首文件
            cat_first_file: dict[str, str] = {}
            for row in doc_rows:
                cat = row["category"] or "meta"
                if cat not in cat_first_file:
                    cat_first_file[cat] = row["file"]

            # 查询库条目
            lib_rows = await db.execute_fetchall(
                "SELECT name, type, source_doc_file FROM subculture_library "
                "WHERE source_package_id = ?",
                (pkg_id,),
            )

        # 每个库条目的 source_doc_file 应等于该分类的首文件（ORDER BY file 后第一个）
        # _import_sample_package 中每分类只 1 个文档，故 source_doc_file = 那个文档 file
        assert len(lib_rows) > 0
        for row in lib_rows:
            # name 形如 "SourceDocTablePkg · physics"
            cat = row["name"].split(" · ", 1)[1]
            expected_file = cat_first_file.get(cat)
            assert row["source_doc_file"] == expected_file, (
                f"分类 {cat} 期望 source_doc_file={expected_file}, 实际={row['source_doc_file']}"
            )

    async def test_extract_library_writes_entry_level_source_doc_file(self, client):
        """D2: extract 后 content.entries[].source_doc_file 各自等于对应 doc.file（entry 级）"""
        import json
        from database import get_db

        pkg_id = await _import_sample_package("SourceDocEntryPkg")

        resp = await client.post(
            "/api/v1/subculture-library/extract",
            json={"package_id": pkg_id},
        )
        assert resp.status_code == 200

        # 查询库条目并解析 content JSON
        async with get_db() as db:
            lib_rows = await db.execute_fetchall(
                "SELECT name, content FROM subculture_library WHERE source_package_id = ?",
                (pkg_id,),
            )

        assert len(lib_rows) > 0
        for row in lib_rows:
            content = json.loads(row["content"])
            assert "entries" in content
            assert len(content["entries"]) > 0
            # 每个 entry 必须含 source_doc_file 字段
            for entry in content["entries"]:
                assert "source_doc_file" in entry, (
                    f"entry {entry.get('key')} 缺少 source_doc_file 字段"
                )
                assert entry["source_doc_file"], (
                    f"entry {entry.get('key')} 的 source_doc_file 为空"
                )

    async def test_extract_library_preserves_legacy_fields(self, client):
        """D2: extract 后 key/value/tags/examples 仍存在（兼容性）"""
        import json
        from database import get_db

        pkg_id = await _import_sample_package("LegacyFieldsPkg")

        resp = await client.post(
            "/api/v1/subculture-library/extract",
            json={"package_id": pkg_id},
        )
        assert resp.status_code == 200

        async with get_db() as db:
            lib_rows = await db.execute_fetchall(
                "SELECT content FROM subculture_library WHERE source_package_id = ?",
                (pkg_id,),
            )

        assert len(lib_rows) > 0
        for row in lib_rows:
            content = json.loads(row["content"])
            for entry in content["entries"]:
                # 旧字段必须保留
                assert "key" in entry
                assert "value" in entry
                assert "tags" in entry
                assert "examples" in entry
                # 新字段也存在
                assert "source_doc_file" in entry
