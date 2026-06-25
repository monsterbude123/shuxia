"""测试 FastAPI 路由"""
import pytest
from subculture.services.import_service import import_from_zip


class TestHealth:
    async def test_health(self, client):
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["version"] == "0.5.0"


class TestPackagesAPI:
    async def test_list_empty(self, client):
        resp = await client.get("/api/packages")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["packages"] == []

    async def test_list_with_package(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get("/api/packages")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1

    async def test_get_package(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(f"/api/packages/{pkg.id}")
        assert resp.status_code == 200
        assert resp.json()["package"]["name"] == pkg.name

    async def test_get_package_not_found(self, client):
        resp = await client.get("/api/packages/nonexistent")
        assert resp.status_code == 404

    async def test_delete_package(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.delete(f"/api/packages/{pkg.id}")
        assert resp.status_code == 200
        # 确认已删除
        resp2 = await client.get(f"/api/packages/{pkg.id}")
        assert resp2.status_code == 404

    async def test_update_package(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.patch(
            f"/api/packages/{pkg.id}",
            json={"name": "更新名称", "author": "新作者"}
        )
        assert resp.status_code == 200
        assert resp.json()["package"]["name"] == "更新名称"


class TestDocumentsAPI:
    async def test_delete_package_not_found(self, client):
        """DELETE 不存在包 → 404"""
        resp = await client.delete("/api/packages/nonexistent")
        assert resp.status_code == 404

    async def test_update_package_not_found(self, client):
        """PATCH 不存在包 → 404"""
        resp = await client.patch("/api/packages/nonexistent", json={"name": "test"})
        assert resp.status_code == 404

    async def test_get_structure(self, client, sample_zip_data):
        """GET /structure 返回分类树"""
        import_resp = await client.post("/api/packages/import/zip", files={"file": ("sample.zip", sample_zip_data)})
        pkg_id = import_resp.json()["package"]["id"]
        # 获取结构
        resp = await client.get(f"/api/packages/{pkg_id}/structure")
        assert resp.status_code == 200
        data = resp.json()
        assert "categories" in data
        assert "doc_count" in data
        assert data["doc_count"] > 0

    async def test_get_structure_not_found(self, client):
        """GET /structure 不存在包 → 404"""
        resp = await client.get("/api/packages/nonexistent/structure")
        assert resp.status_code == 404

    async def test_patch_unsupported_field(self, client, sample_zip_data):
        """PATCH 不支持字段被忽略"""
        import_resp = await client.post("/api/packages/import/zip", files={"file": ("sample.zip", sample_zip_data)})
        pkg_id = import_resp.json()["package"]["id"]
        resp = await client.patch(f"/api/packages/{pkg_id}", json={"invalid_field": "x"})
        # 应该 200 或 422，但要确保不崩溃
        assert resp.status_code == 422


    async def test_list_docs(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(f"/api/packages/{pkg.id}/docs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 4
        assert len(data["docs"]) == 4

    async def test_get_doc_content(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(f"/api/packages/{pkg.id}/docs/physics_decl.md")
        assert resp.status_code == 200
        data = resp.json()
        assert "灵气" in data["content"]

    async def test_get_doc_not_found(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(f"/api/packages/{pkg.id}/docs/nonexistent.md")
        assert resp.status_code == 404

    async def test_search_docs(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(
            f"/api/packages/{pkg.id}/docs/search",
            params={"q": "灵气"}
        )
        assert resp.status_code == 200
        results = resp.json()
        assert len(results) > 0


class TestImportExportAPI:
    async def test_import_zip(self, client, sample_zip_data):
        import io
        resp = await client.post(
            "/api/packages/import/zip",
            files={"file": ("test.zip", io.BytesIO(sample_zip_data), "application/zip")}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"]
        assert data["package"]["name"] == "玄黄界基础设定"

    async def test_import_zip_no_file(self, client):
        resp = await client.post("/api/packages/import/zip")
        assert resp.status_code == 422  # FastAPI validation error

    async def test_import_zip_wrong_extension(self, client):
        import io
        resp = await client.post(
            "/api/packages/import/zip",
            files={"file": ("test.txt", io.BytesIO(b"hello"), "text/plain")}
        )
        assert resp.status_code == 400
        assert "zip" in resp.json()["detail"].lower()

    async def test_preview_zip(self, client, sample_zip_data):
        import io
        resp = await client.post(
            "/api/packages/import/preview",
            files={"file": ("test.zip", io.BytesIO(sample_zip_data), "application/zip")}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "玄黄界基础设定"

    async def test_export(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(f"/api/packages/{pkg.id}/export")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/zip"


class TestValidationAPI:
    async def test_validate(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.post(f"/api/packages/{pkg.id}/validate")
        assert resp.status_code == 200
        data = resp.json()
        assert data["report"]["total_score"] > 0
        assert len(data["report"]["dimensions"]) == 5

    async def test_get_validation(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        # 先触发验证
        await client.post(f"/api/packages/{pkg.id}/validate")
        resp = await client.get(f"/api/packages/{pkg.id}/validate")
        assert resp.status_code == 200
        data = resp.json()
        assert "report" in data

    async def test_get_graph(self, client, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(f"/api/packages/{pkg.id}/graph")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["graph"]["nodes"]) == 4
        assert len(data["graph"]["edges"]) >= 1

    async def test_validate_nonexistent_package(self, client):
        resp = await client.post("/api/packages/nonexistent/validate")
        assert resp.status_code == 404

    async def test_preview_returns_doc_engine_mapping(self, client, sample_zip_data):
        """preview 端点应返回 doc_engine_mapping，标注每份文档的引擎消费层级和目标"""
        pkg = await import_from_zip(sample_zip_data)
        resp = await client.get(f"/api/packages/{pkg.id}/preview")
        assert resp.status_code == 200
        data = resp.json()
        assert "doc_engine_mapping" in data["preview"]
        mapping = data["preview"]["doc_engine_mapping"]
        # 验证结构: {file: {consumed_by: [...], layer: "T0"|"T1"|"T2"|"T3"}}
        for file, info in mapping.items():
            assert "consumed_by" in info, f"{file} 缺少 consumed_by"
            assert "layer" in info, f"{file} 缺少 layer"
            assert info["layer"] in ("T0", "T1", "T2", "T3"), f"{file} layer 值非法: {info['layer']}"
        # 验证 physics 类文档映射到 T0(taboos) + T2(world_info)
        physics_docs = [f for f, info in mapping.items() if "taboos" in info["consumed_by"]]
        assert len(physics_docs) > 0, "physics 类文档应被提取到 taboos"
        # 验证 character/faction 类文档映射到 T1(characters)
        char_docs = [f for f, info in mapping.items() if "characters" in info["consumed_by"]]
        assert len(char_docs) > 0, "faction 类文档应被提取到 characters"


class TestErrorHandling:
    async def test_404_on_invalid_route(self, client):
        resp = await client.get("/api/nonexistent")
        assert resp.status_code == 404

    async def test_cors_headers(self, client):
        resp = await client.options(
            "/api/packages",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            }
        )
        # OPTIONS 预检请求
        assert resp.status_code in (200, 405)
