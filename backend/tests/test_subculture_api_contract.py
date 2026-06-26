"""P2 后端 API 契约测试 — 5 个新端点 + 错误码（design.md §3.3）

覆盖：
  - POST /api/v1/subculture/extract/{package_id}（任务 2.1, spec import-extract-merge scenario 1）
  - GET  /api/v1/subculture/entries/{entry_id}/source（任务 2.2, spec subculture-source-tracing scenario 4）
  - GET  /api/v1/subculture/entries/{entry_id}/diff（任务 2.3, spec parse-diff-view scenario 1-3）
  - POST /api/v1/subculture/packages/{package_id}/reparse（任务 2.4, spec reparse-library-sync scenario 5）
  - GET  /api/v1/subculture/library?package_id=&source_doc_file=（任务 2.5, spec subculture-library-browse scenario 1）

每个循环按 TDD 红→绿：先写测试确认 RED，再实现路由确认 GREEN。
任务 2.6 在文件末尾追加跨端点契约 + 错误码集成测试。
"""
import io
import json
import zipfile

import pytest
import yaml


async def _import_sample_package(name: str = "P2ContractPkg") -> str:
    """导入最小亚文化包（3 文档：physics/style/culture），返回 package_id。

    与 test_subculture_library_api 同构，但本文件独立维护避免相互污染。
    """
    from subculture.services.import_service import import_from_zip

    manifest = {
        "meta": {
            "name": name,
            "version": "1.0.0",
            "description": "p2 contract test",
        },
        "docs": {
            "categories": [
                {"key": "physics", "label": "物理"},
                {"key": "style", "label": "文风"},
                {"key": "culture", "label": "文化"},
            ],
            "entries": [
                {"file": "docs/physics.md", "title": "灵气定律", "category": "physics",
                 "load_triggers": ["灵气"]},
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


async def _extract_and_get_first_entry_id(client, pkg_id: str) -> str:
    """extract 后查询库，返回首个 extract 产生的条目 ID（source_doc_file IS NOT NULL）。"""
    resp = await client.post(
        "/api/v1/subculture/extract/" + pkg_id,
    )
    assert resp.status_code == 200, f"extract 失败: {resp.text}"

    # 直接查 DB 避免依赖循环 5 的 GET /library 端点
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id FROM subculture_library "
            "WHERE source_package_id = ? AND source_doc_file IS NOT NULL "
            "ORDER BY id LIMIT 1",
            (pkg_id,),
        )
    assert len(rows) > 0, "extract 后库中应有条目"
    return rows[0]["id"]


# ============================================================================
# 循环 1: POST /api/v1/subculture/extract/{package_id}（任务 2.1）
# ============================================================================

@pytest.mark.asyncio
class TestExtractPathParam:
    """任务 2.1: POST /api/v1/subculture/extract/{package_id} 路径参数形式"""

    async def test_extract_path_param_returns_200(self, client):
        """路径参数形式 extract 返回 200，响应含 package_id/extracted/created_count"""
        pkg_id = await _import_sample_package("ExtractPathPkg")

        resp = await client.post("/api/v1/subculture/extract/" + pkg_id)
        assert resp.status_code == 200, f"期望 200, 实际 {resp.status_code}: {resp.text}"
        data = resp.json()
        assert data["package_id"] == pkg_id
        assert isinstance(data["extracted"], list)
        assert isinstance(data["created_count"], int)
        assert data["created_count"] > 0
        # extracted 每项含 type/name/entries/skipped
        for item in data["extracted"]:
            assert "type" in item
            assert "name" in item
            assert "entries" in item
            assert "skipped" in item

    async def test_extract_path_param_package_not_found_404(self, client):
        """不存在的 package_id 返回 404"""
        resp = await client.post("/api/v1/subculture/extract/nonexistent_pkg")
        assert resp.status_code == 404

    async def test_extract_path_param_idempotent(self, client):
        """重复 extract 第二次 created_count=0（幂等）"""
        pkg_id = await _import_sample_package("ExtractIdempotentPkg")

        resp1 = await client.post("/api/v1/subculture/extract/" + pkg_id)
        assert resp1.status_code == 200
        assert resp1.json()["created_count"] > 0

        resp2 = await client.post("/api/v1/subculture/extract/" + pkg_id)
        assert resp2.status_code == 200
        assert resp2.json()["created_count"] == 0


# ============================================================================
# 循环 2: GET /api/v1/subculture/entries/{entry_id}/source（任务 2.2）
# ============================================================================

@pytest.mark.asyncio
class TestEntrySource:
    """任务 2.2: GET /api/v1/subculture/entries/{entry_id}/source

    spec subculture-source-tracing scenario 4-5
    """

    async def test_get_entry_source_returns_content(self, client):
        """entry 存在 + 原文存在 → 返回 source_doc_file + content + exists=true"""
        pkg_id = await _import_sample_package("SourcePkg")
        entry_id = await _extract_and_get_first_entry_id(client, pkg_id)

        resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/source")
        assert resp.status_code == 200, f"期望 200, 实际 {resp.status_code}: {resp.text}"
        data = resp.json()
        assert data["entry_id"] == entry_id
        assert data["source_doc_file"], "source_doc_file 应非空"
        assert data["source_package_id"] == pkg_id
        assert "content" in data
        assert isinstance(data["content"], str)
        assert data["exists"] is True

    async def test_get_entry_source_entry_not_found_404(self, client):
        """entry 不存在返回 404"""
        resp = await client.get("/api/v1/subculture/entries/nonexistent_entry/source")
        assert resp.status_code == 404

    async def test_get_entry_source_doc_deleted_returns_exists_false(self, client):
        """原文已被删除（documents 表无对应行）→ exists=false（spec scenario 5）"""
        from database import get_db

        pkg_id = await _import_sample_package("SourceDeletedPkg")
        entry_id = await _extract_and_get_first_entry_id(client, pkg_id)

        # 把 documents 表中该包的对应文件删除（模拟原文被删）
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT source_doc_file FROM subculture_library WHERE id = ?",
                (entry_id,),
            )
            source_file = rows[0]["source_doc_file"]
            await db.execute(
                "DELETE FROM documents WHERE package_id = ? AND file = ?",
                (pkg_id, source_file),
            )
            await db.commit()

        resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/source")
        assert resp.status_code == 200
        data = resp.json()
        assert data["exists"] is False
        assert data["source_doc_file"] == source_file

    async def test_get_entry_source_no_source_file_returns_exists_false(self, client):
        """entry 无 source_doc_file（手工条目）→ exists=false"""
        # 插入一条手工条目（source_doc_file=NULL）
        from database import get_db
        async with get_db() as db:
            await db.execute(
                "INSERT INTO subculture_library "
                "(id, type, name, content, tags, source_package_id, source_doc_file) "
                "VALUES (?, ?, ?, ?, ?, NULL, NULL)",
                ("manual-source-001", "style", "手工条目",
                 '{"entries": [{"key": "自定义", "value": "用户输入"}]}', "[]"),
            )
            await db.commit()

        resp = await client.get("/api/v1/subculture/entries/manual-source-001/source")
        assert resp.status_code == 200
        data = resp.json()
        assert data["exists"] is False
        assert data["source_doc_file"] is None


# ============================================================================
# 循环 3: GET /api/v1/subculture/entries/{entry_id}/diff（任务 2.3）
# ============================================================================

@pytest.mark.asyncio
class TestEntryDiff:
    """任务 2.3: GET /api/v1/subculture/entries/{entry_id}/diff

    spec parse-diff-view scenario 1-3
    返回 raw_markdown + parsed 字段 + referenced_count
    """

    async def test_get_entry_diff_returns_raw_and_parsed(self, client):
        """entry 存在 + 原文存在 → 返回 raw_markdown + parsed + referenced_count"""
        pkg_id = await _import_sample_package("DiffPkg")
        entry_id = await _extract_and_get_first_entry_id(client, pkg_id)

        resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/diff")
        assert resp.status_code == 200, f"期望 200, 实际 {resp.status_code}: {resp.text}"
        data = resp.json()
        assert data["entry_id"] == entry_id
        assert data["source_doc_file"], "source_doc_file 应非空"
        # raw_markdown 来自 documents.content
        assert isinstance(data["raw_markdown"], str)
        # parsed 含 title/category/description/load_triggers
        parsed = data["parsed"]
        assert isinstance(parsed, dict)
        assert "title" in parsed
        assert "category" in parsed
        assert "description" in parsed
        assert "load_triggers" in parsed
        assert isinstance(parsed["load_triggers"], list)
        # referenced_count 为正整数（至少 1，因为该 entry 自己引用了 source_doc_file）
        assert isinstance(data["referenced_count"], int)
        assert data["referenced_count"] >= 1

    async def test_get_entry_diff_not_found_404(self, client):
        """entry 不存在返回 404"""
        resp = await client.get("/api/v1/subculture/entries/nonexistent_entry/diff")
        assert resp.status_code == 404

    async def test_get_entry_diff_no_source_file_returns_nulls(self, client):
        """entry 无 source_doc_file（手工条目）→ raw_markdown=null, parsed 字段 null（spec scenario 3-4）"""
        from database import get_db
        async with get_db() as db:
            await db.execute(
                "INSERT INTO subculture_library "
                "(id, type, name, content, tags, source_package_id, source_doc_file) "
                "VALUES (?, ?, ?, ?, ?, NULL, NULL)",
                ("manual-diff-001", "style", "手工条目",
                 '{"entries": [{"key": "自定义", "value": "用户输入"}]}', "[]"),
            )
            await db.commit()

        resp = await client.get("/api/v1/subculture/entries/manual-diff-001/diff")
        assert resp.status_code == 200
        data = resp.json()
        assert data["source_doc_file"] is None
        assert data["raw_markdown"] is None
        assert data["referenced_count"] == 0
        parsed = data["parsed"]
        assert parsed["title"] is None
        assert parsed["category"] is None
        assert parsed["description"] is None
        assert parsed["load_triggers"] == []

    async def test_get_entry_diff_doc_deleted_returns_null_parsed(self, client):
        """原文已删除 → raw_markdown=null, parsed 全字段 null"""
        from database import get_db

        pkg_id = await _import_sample_package("DiffDeletedPkg")
        entry_id = await _extract_and_get_first_entry_id(client, pkg_id)

        # 删除该 entry 的 source_doc_file 对应的 documents 行
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT source_doc_file FROM subculture_library WHERE id = ?",
                (entry_id,),
            )
            source_file = rows[0]["source_doc_file"]
            await db.execute(
                "DELETE FROM documents WHERE package_id = ? AND file = ?",
                (pkg_id, source_file),
            )
            await db.commit()

        resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/diff")
        assert resp.status_code == 200
        data = resp.json()
        assert data["source_doc_file"] == source_file
        assert data["raw_markdown"] is None
        parsed = data["parsed"]
        assert parsed["title"] is None
        assert parsed["category"] is None
        # referenced_count 仍按 subculture_library 统计，entry 自己仍引用
        assert data["referenced_count"] >= 1

    async def test_get_entry_diff_referenced_count_aggregates(self, client):
        """referenced_count = COUNT(subculture_library WHERE source_doc_file=该 entry 的 file)"""
        from database import get_db

        pkg_id = await _import_sample_package("DiffRefCountPkg")
        entry_id = await _extract_and_get_first_entry_id(client, pkg_id)

        # 取该 entry 的 source_doc_file
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT source_doc_file FROM subculture_library WHERE id = ?",
                (entry_id,),
            )
            source_file = rows[0]["source_doc_file"]
            # 额外插入 2 条引用同一 source_doc_file 的库条目
            await db.executemany(
                "INSERT INTO subculture_library "
                "(id, type, name, content, tags, source_package_id, source_doc_file) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    ("ref-extra-1", "style", "额外引用1", '{"entries": []}', "[]", pkg_id, source_file),
                    ("ref-extra-2", "style", "额外引用2", '{"entries": []}', "[]", pkg_id, source_file),
                ],
            )
            await db.commit()

        resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/diff")
        assert resp.status_code == 200
        data = resp.json()
        # entry 自身 + 2 个额外引用 = 3
        assert data["referenced_count"] == 3, (
            f"期望 referenced_count=3, 实际={data['referenced_count']}"
        )


# ============================================================================
# 循环 4: POST /api/v1/subculture/packages/{package_id}/reparse（任务 2.4）
# ============================================================================

@pytest.mark.asyncio
class TestReparseAlias:
    """任务 2.4: POST /api/v1/subculture/packages/{package_id}/reparse

    P1 已实现 /api/packages/{id}/reparse，本端点为路径别名。
    spec reparse-library-sync scenario 5：响应含三计数。
    """

    async def test_reparse_alias_returns_three_counts(self, client, monkeypatch):
        """路径别名 reparse 返回 success + 三计数 + 兼容字段"""
        from subculture.services import import_service

        pkg_id = await _import_sample_package("ReparseAliasPkg")

        # 先 extract 创建库条目（3 个：physics/style/culture）
        extract_resp = await client.post("/api/v1/subculture/extract/" + pkg_id)
        assert extract_resp.status_code == 200
        assert extract_resp.json()["created_count"] == 3

        # Mock _infer_category 全部返回 "technique"（触发重建）
        async def mock_infer(filename: str, content: str) -> str:
            return "technique"

        monkeypatch.setattr(import_service, "_infer_category", mock_infer)

        resp = await client.post(f"/api/v1/subculture/packages/{pkg_id}/reparse")
        assert resp.status_code == 200, f"期望 200, 实际 {resp.status_code}: {resp.text}"
        data = resp.json()
        assert data["success"] is True
        # 三计数（spec scenario 5）
        assert "updated_docs" in data
        assert "deleted_items" in data
        assert "created_items" in data
        assert data["updated_docs"] == 3
        assert data["deleted_items"] == 3
        assert data["created_items"] == 1
        # 兼容旧前端字段
        assert "reclassified" in data
        assert "total" in data

    async def test_reparse_alias_package_not_found_404(self, client):
        """包不存在返回 404"""
        resp = await client.post("/api/v1/subculture/packages/nonexistent_pkg/reparse")
        assert resp.status_code == 404

    async def test_reparse_alias_idempotent_no_duplicates(self, client, monkeypatch):
        """第二次 reparse（无变化）不产生重复条目（spec scenario 3 核心幂等性）"""
        from subculture.services import import_service

        pkg_id = await _import_sample_package("ReparseIdempotentPkg")
        await client.post("/api/v1/subculture/extract/" + pkg_id)

        # Mock _infer_category 返回与原 category 相同的值（不变）
        async def mock_infer(filename: str, content: str) -> str:
            # 与 _import_sample_package 的初始 category 一致
            if "physics" in filename:
                return "physics"
            if "style" in filename:
                return "style"
            if "culture" in filename:
                return "culture"
            return "meta"

        monkeypatch.setattr(import_service, "_infer_category", mock_infer)

        # 第一次 reparse
        resp1 = await client.post(f"/api/v1/subculture/packages/{pkg_id}/reparse")
        assert resp1.status_code == 200
        # 注意：P1 实现 UPDATE 即使 category 未变也计 rowcount，故 updated_docs 不强制为 0
        # 核心幂等性在第二次 reparse 验证

        # 第二次 reparse（同样无变化）
        resp2 = await client.post(f"/api/v1/subculture/packages/{pkg_id}/reparse")
        assert resp2.status_code == 200

        # 核心幂等性：库中条目数应保持 3（不产生重复）
        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT COUNT(*) as cnt FROM subculture_library WHERE source_package_id = ?",
                (pkg_id,),
            )
        assert rows[0]["cnt"] == 3, "库中应保持 3 条（不重复）"


# ============================================================================
# 循环 5: GET /api/v1/subculture/library?package_id=&source_doc_file=（任务 2.5）
# ============================================================================

@pytest.mark.asyncio
class TestLibraryEndpoint:
    """任务 2.5: GET /api/v1/subculture/library

    spec subculture-library-browse scenario 1
    - 响应 items 每项含 source_doc_file 字段
    - 支持 package_id query 过滤
    - 支持 source_doc_file query 过滤（spec L1-050 scenario 6 反向跳转）
    """

    async def test_library_returns_source_doc_file_field(self, client):
        """响应 items 每项含 source_doc_file 字段"""
        pkg_id = await _import_sample_package("LibraryFieldPkg")
        await client.post("/api/v1/subculture/extract/" + pkg_id)

        resp = await client.get("/api/v1/subculture/library")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) > 0
        for item in data["items"]:
            assert "source_doc_file" in item, "每个 item 必须含 source_doc_file 字段"
            assert "id" in item
            assert "type" in item
            assert "name" in item
            assert "content" in item
            assert "tags" in item

    async def test_library_filter_by_package_id(self, client):
        """package_id query 过滤生效"""
        pkg1 = await _import_sample_package("LibFilterPkg1")
        pkg2 = await _import_sample_package("LibFilterPkg2")
        await client.post("/api/v1/subculture/extract/" + pkg1)
        await client.post("/api/v1/subculture/extract/" + pkg2)

        resp = await client.get(f"/api/v1/subculture/library?package_id={pkg1}")
        assert resp.status_code == 200
        data = resp.json()
        # 所有条目 source_package_id 应为 pkg1
        for item in data["items"]:
            assert item["source_package_id"] == pkg1, (
                f"期望 source_package_id={pkg1}, 实际={item['source_package_id']}"
            )

    async def test_library_filter_by_source_doc_file(self, client):
        """source_doc_file query 过滤生效（spec L1-050 scenario 6 反向跳转）"""
        pkg_id = await _import_sample_package("LibFilterSourcePkg")
        await client.post("/api/v1/subculture/extract/" + pkg_id)

        # 取一个 source_doc_file 作为过滤条件
        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT DISTINCT source_doc_file FROM subculture_library "
                "WHERE source_package_id = ? AND source_doc_file IS NOT NULL LIMIT 1",
                (pkg_id,),
            )
        target_file = rows[0]["source_doc_file"]

        resp = await client.get(f"/api/v1/subculture/library?source_doc_file={target_file}")
        assert resp.status_code == 200
        data = resp.json()
        for item in data["items"]:
            assert item["source_doc_file"] == target_file, (
                f"期望 source_doc_file={target_file}, 实际={item['source_doc_file']}"
            )

    async def test_library_filter_combined(self, client):
        """package_id + source_doc_file 组合过滤"""
        pkg_id = await _import_sample_package("LibFilterCombinedPkg")
        await client.post("/api/v1/subculture/extract/" + pkg_id)

        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT DISTINCT source_doc_file FROM subculture_library "
                "WHERE source_package_id = ? AND source_doc_file IS NOT NULL LIMIT 1",
                (pkg_id,),
            )
        target_file = rows[0]["source_doc_file"]

        resp = await client.get(
            f"/api/v1/subculture/library?package_id={pkg_id}&source_doc_file={target_file}"
        )
        assert resp.status_code == 200
        data = resp.json()
        for item in data["items"]:
            assert item["source_package_id"] == pkg_id
            assert item["source_doc_file"] == target_file

    async def test_library_empty_result(self, client):
        """无匹配条目返回空列表 + total=0"""
        resp = await client.get("/api/v1/subculture/library?package_id=nonexistent_pkg")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0


# ============================================================================
# 循环 6: 跨端点契约 + 错误码集成测试（任务 2.6）
# ============================================================================

@pytest.mark.asyncio
class TestApiContractIntegration:
    """任务 2.6: 5 个端点契约 + 错误码集成测试

    汇总验证 design.md §3.3 的 5 个端点契约完整性。
    """

    async def test_extract_endpoint_contract(self, client):
        """2.1 契约：POST /extract/{package_id} 响应字段完整"""
        pkg_id = await _import_sample_package("ContractExtractPkg")
        resp = await client.post("/api/v1/subculture/extract/" + pkg_id)
        assert resp.status_code == 200
        data = resp.json()
        # design.md §3.3.1 契约字段
        assert set(data.keys()) >= {"package_id", "extracted", "created_count"}
        assert isinstance(data["package_id"], str)
        assert isinstance(data["extracted"], list)
        assert isinstance(data["created_count"], int)
        # extracted 每项契约
        for item in data["extracted"]:
            assert set(item.keys()) >= {"type", "name", "entries", "skipped"}

    async def test_get_entry_source_contract(self, client):
        """2.2 契约：GET /entries/{entry_id}/source 响应字段完整"""
        pkg_id = await _import_sample_package("ContractSourcePkg")
        entry_id = await _extract_and_get_first_entry_id(client, pkg_id)

        resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/source")
        assert resp.status_code == 200
        data = resp.json()
        # design.md §3.3.2 契约字段
        assert set(data.keys()) >= {"entry_id", "source_doc_file", "exists"}
        assert isinstance(data["entry_id"], str)
        assert isinstance(data["exists"], bool)
        # exists=true 时应有 source_package_id + content
        if data["exists"]:
            assert "source_package_id" in data
            assert "content" in data

    async def test_get_entry_diff_contract(self, client):
        """2.3 契约：GET /entries/{entry_id}/diff 响应字段完整"""
        pkg_id = await _import_sample_package("ContractDiffPkg")
        entry_id = await _extract_and_get_first_entry_id(client, pkg_id)

        resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/diff")
        assert resp.status_code == 200
        data = resp.json()
        # design.md §3.3.3 契约字段
        assert set(data.keys()) >= {"entry_id", "source_doc_file", "raw_markdown", "parsed", "referenced_count"}
        assert isinstance(data["entry_id"], str)
        assert isinstance(data["referenced_count"], int)
        # parsed 子对象契约
        parsed = data["parsed"]
        assert set(parsed.keys()) >= {"title", "category", "description", "load_triggers"}
        assert isinstance(parsed["load_triggers"], list)

    async def test_reparse_endpoint_contract(self, client, monkeypatch):
        """2.4 契约：POST /packages/{package_id}/reparse 响应含三计数 + 兼容字段"""
        from subculture.services import import_service

        pkg_id = await _import_sample_package("ContractReparsePkg")
        await client.post("/api/v1/subculture/extract/" + pkg_id)

        async def mock_infer(filename: str, content: str) -> str:
            return "technique"
        monkeypatch.setattr(import_service, "_infer_category", mock_infer)

        resp = await client.post(f"/api/v1/subculture/packages/{pkg_id}/reparse")
        assert resp.status_code == 200
        data = resp.json()
        # design.md §3.3.4 契约字段
        assert set(data.keys()) >= {
            "success", "reclassified", "total",
            "updated_docs", "deleted_items", "created_items"
        }
        assert isinstance(data["success"], bool)
        assert isinstance(data["updated_docs"], int)
        assert isinstance(data["deleted_items"], int)
        assert isinstance(data["created_items"], int)

    async def test_library_endpoint_contract(self, client):
        """2.5 契约：GET /library 响应 items 含 source_doc_file 字段"""
        pkg_id = await _import_sample_package("ContractLibraryPkg")
        await client.post("/api/v1/subculture/extract/" + pkg_id)

        resp = await client.get("/api/v1/subculture/library")
        assert resp.status_code == 200
        data = resp.json()
        # design.md §3.3.5 契约字段
        assert set(data.keys()) >= {"items", "total"}
        assert isinstance(data["items"], list)
        assert isinstance(data["total"], int)
        # items 每项契约（含 source_doc_file）
        for item in data["items"]:
            assert set(item.keys()) >= {
                "id", "type", "name", "content", "tags",
                "source_package_id", "source_doc_file", "created_at"
            }
            # source_doc_file 类型检查：str 或 None
            assert item["source_doc_file"] is None or isinstance(item["source_doc_file"], str)

    async def test_error_codes_404_all_endpoints(self, client):
        """所有端点不存在资源返回 404"""
        # 2.1 extract 不存在包
        resp = await client.post("/api/v1/subculture/extract/nonexistent_pkg")
        assert resp.status_code == 404

        # 2.2 entry source 不存在 entry
        resp = await client.get("/api/v1/subculture/entries/nonexistent/source")
        assert resp.status_code == 404

        # 2.3 entry diff 不存在 entry
        resp = await client.get("/api/v1/subculture/entries/nonexistent/diff")
        assert resp.status_code == 404

        # 2.4 reparse 不存在包
        resp = await client.post("/api/v1/subculture/packages/nonexistent_pkg/reparse")
        assert resp.status_code == 404

    async def test_full_workflow_extract_source_diff(self, client):
        """端到端：extract → source → diff 完整流程契约"""
        pkg_id = await _import_sample_package("WorkflowPkg")

        # 1. extract
        extract_resp = await client.post("/api/v1/subculture/extract/" + pkg_id)
        assert extract_resp.status_code == 200
        assert extract_resp.json()["created_count"] > 0

        # 2. library 列表验证
        list_resp = await client.get(f"/api/v1/subculture/library?package_id={pkg_id}")
        assert list_resp.status_code == 200
        items = list_resp.json()["items"]
        assert len(items) > 0

        # 3. 对每个 entry 验证 source + diff 端点
        for item in items:
            entry_id = item["id"]
            # source 端点
            source_resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/source")
            assert source_resp.status_code == 200
            # diff 端点
            diff_resp = await client.get(f"/api/v1/subculture/entries/{entry_id}/diff")
            assert diff_resp.status_code == 200
