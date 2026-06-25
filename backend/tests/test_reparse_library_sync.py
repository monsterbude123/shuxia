"""reparse 同步事务测试 — D3 全删全建 + 手工条目保留 + 事务回滚（spec reparse-library-sync scenario 1-7）

覆盖 api_reparse_package 改造后的同步事务行为：
  - reparse 后库条目正确重建（旧条目删除 + 新条目创建）
  - 手工条目（source_doc_file IS NULL）保留
  - 事务失败时回滚，documents 与 library 保持原状
"""
import io
import json
import zipfile

import pytest
import yaml


async def _import_sample_package_for_reparse(name: str = "ReparseTestPkg") -> str:
    """导入一个最小亚文化包（3 文档：physics/style/culture），返回 package_id。"""
    from subculture.services.import_service import import_from_zip

    manifest = {
        "meta": {
            "name": name,
            "version": "1.0.0",
            "description": "reparse sync test",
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


async def _extract_library(client, pkg_id: str) -> dict:
    """调用 extract API，返回响应 JSON。"""
    resp = await client.post(
        "/api/v1/subculture-library/extract",
        json={"package_id": pkg_id},
    )
    assert resp.status_code == 200, f"extract 失败: {resp.text}"
    return resp.json()


@pytest.mark.asyncio
class TestReparseLibrarySync:
    """D3: api_reparse_package 同步事务测试"""

    async def test_reparse_rebuilds_library_entries(self, client, monkeypatch):
        """reparse 后旧条目删除、新条目创建、计数正确（spec scenario 1-3）"""
        from subculture.services import import_service

        pkg_id = await _import_sample_package_for_reparse("RebuildPkg")

        # 1. 先 extract 创建库条目（3 个：physics/style/culture）
        extract_resp = await _extract_library(client, pkg_id)
        assert extract_resp["created_count"] == 3

        # 2. Mock _infer_category 全部返回 "technique"（模拟分类全变）
        async def mock_infer(filename: str, content: str) -> str:
            return "technique"

        monkeypatch.setattr(import_service, "_infer_category", mock_infer)

        # 3. 调用 reparse
        resp = await client.post(f"/api/packages/{pkg_id}/reparse")
        assert resp.status_code == 200, f"reparse 失败: {resp.text}"
        data = resp.json()

        # 4. 验证三计数响应
        assert data["success"] is True
        assert data["updated_docs"] == 3, f"期望 updated_docs=3, 实际={data['updated_docs']}"
        assert data["deleted_items"] == 3, f"期望 deleted_items=3, 实际={data['deleted_items']}"
        assert data["created_items"] == 1, f"期望 created_items=1, 实际={data['created_items']}"
        # 兼容旧前端字段
        assert "reclassified" in data
        assert "total" in data

        # 5. 验证 DB 状态：旧条目已删，新条目已建
        from database import get_db
        async with get_db() as db:
            lib_rows = await db.execute_fetchall(
                "SELECT name, type, source_doc_file FROM subculture_library "
                "WHERE source_package_id = ?",
                (pkg_id,),
            )
            doc_rows = await db.execute_fetchall(
                "SELECT file, category FROM documents WHERE package_id = ? ORDER BY file",
                (pkg_id,),
            )

        # documents.category 全部改为 technique
        for row in doc_rows:
            assert row["category"] == "technique", (
                f"{row['file']} 期望 category=technique, 实际={row['category']}"
            )

        # 库中只剩 1 个条目（technique）
        assert len(lib_rows) == 1, f"期望 1 个库条目, 实际 {len(lib_rows)}"
        assert lib_rows[0]["name"] == "RebuildPkg · technique"
        assert lib_rows[0]["source_doc_file"] is not None

    async def test_reparse_preserves_manual_entries(self, client, monkeypatch):
        """手工条目（source_doc_file IS NULL）保留（spec scenario 7）"""
        from subculture.services import import_service
        from database import get_db

        pkg_id = await _import_sample_package_for_reparse("ManualPkg")
        await _extract_library(client, pkg_id)

        # 插入一条手工条目（source_doc_file=NULL）
        async with get_db() as db:
            await db.execute(
                "INSERT INTO subculture_library (id, type, name, content, tags, source_package_id, source_doc_file) "
                "VALUES (?, ?, ?, ?, ?, ?, NULL)",
                ("manual-001", "style", "我的手工条目",
                 '{"entries": [{"key": "自定义", "value": "用户输入"}]}',
                 "[]", None),
            )
            await db.commit()

        # Mock _infer_category 返回 technique（触发重建）
        async def mock_infer(filename: str, content: str) -> str:
            return "technique"

        monkeypatch.setattr(import_service, "_infer_category", mock_infer)

        # 调用 reparse
        resp = await client.post(f"/api/packages/{pkg_id}/reparse")
        assert resp.status_code == 200, f"reparse 失败: {resp.text}"
        data = resp.json()
        assert data["success"] is True

        # 验证手工条目仍存在
        async with get_db() as db:
            manual_rows = await db.execute_fetchall(
                "SELECT id, name FROM subculture_library WHERE id = ?",
                ("manual-001",),
            )
            all_rows = await db.execute_fetchall(
                "SELECT id, name, source_doc_file FROM subculture_library "
                "WHERE source_package_id = ? OR id = ?",
                (pkg_id, "manual-001"),
            )

        assert len(manual_rows) == 1, "手工条目应保留"
        assert manual_rows[0]["name"] == "我的手工条目"

        # extract 产生的旧条目（source_doc_file IS NOT NULL）已删除并重建
        extract_entries = [r for r in all_rows if r["source_doc_file"] is not None]
        assert len(extract_entries) == 1, "应只剩 1 个 extract 条目（technique）"
        assert extract_entries[0]["name"] == "ManualPkg · technique"

    async def test_reparse_transaction_rollback_on_failure(self, client, monkeypatch):
        """reparse 事务失败时回滚，documents 与 library 保持原状（spec scenario 4）"""
        from subculture.services import import_service, library_sync_service
        from database import get_db

        pkg_id = await _import_sample_package_for_reparse("RollbackPkg")
        await _extract_library(client, pkg_id)

        # 记录初始状态
        async with get_db() as db:
            initial_docs = await db.execute_fetchall(
                "SELECT file, category FROM documents WHERE package_id = ? ORDER BY file",
                (pkg_id,),
            )
            initial_lib_count = await db.execute_fetchall(
                "SELECT COUNT(*) as cnt FROM subculture_library WHERE source_package_id = ?",
                (pkg_id,),
            )
        initial_categories = {r["file"]: r["category"] for r in initial_docs}
        initial_count = initial_lib_count[0]["cnt"]

        # Mock _infer_category 返回 technique（触发 UPDATE）
        async def mock_infer(filename: str, content: str) -> str:
            return "technique"

        monkeypatch.setattr(import_service, "_infer_category", mock_infer)

        # Mock extract_library_inner 抛异常（触发事务内回滚）
        async def mock_extract_raise(db, package_id):
            raise RuntimeError("simulated library rebuild failure")

        monkeypatch.setattr(library_sync_service, "extract_library_inner", mock_extract_raise)

        # 调用 reparse → 应失败
        resp = await client.post(f"/api/packages/{pkg_id}/reparse")
        assert resp.status_code == 500, f"期望 500, 实际 {resp.status_code}: {resp.text}"

        # 验证 documents.category 未变更（事务回滚）
        async with get_db() as db:
            post_docs = await db.execute_fetchall(
                "SELECT file, category FROM documents WHERE package_id = ? ORDER BY file",
                (pkg_id,),
            )
            post_lib_count = await db.execute_fetchall(
                "SELECT COUNT(*) as cnt FROM subculture_library WHERE source_package_id = ?",
                (pkg_id,),
            )

        post_categories = {r["file"]: r["category"] for r in post_docs}
        assert post_categories == initial_categories, (
            f"documents.category 应回滚到初始状态。初始={initial_categories}, 实际={post_categories}"
        )

        # 验证 library 条目数未变更（事务回滚）
        post_count = post_lib_count[0]["cnt"]
        assert post_count == initial_count, (
            f"library 条目数应回滚到初始值。初始={initial_count}, 实际={post_count}"
        )
