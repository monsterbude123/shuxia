"""数据库迁移测试 — 覆盖 schema 演进的幂等性 / 历史数据容忍 / 新字段默认值。

D1: subculture_library 增加 source_doc_file 字段（spec subculture-source-tracing scenario 1-2）
"""
import pytest

from database import init_db, get_db


class TestMigrateSubcultureLibrarySourceDoc:
    """D1: subculture_library.source_doc_file 迁移测试"""

    async def test_migrate_subculture_library_source_doc_idempotent(self, temp_data_dir):
        """重复执行 init_db 不报错（幂等性）"""
        # 第一次 init_db 已由 fixture 完成；再调用一次不应抛异常
        await init_db()
        # 第三次也确认
        await init_db()

        # 验证 source_doc_file 列存在
        async with get_db() as db:
            cursor = await db.execute("PRAGMA table_info(subculture_library)")
            cols = {row[1] for row in await cursor.fetchall()}
        assert "source_doc_file" in cols

    async def test_migrate_subculture_library_source_doc_historical_null(self, temp_data_dir):
        """历史无 source_doc_file 条目查询返回 null（不抛 500）"""
        # 直接插入一条不带 source_doc_file 的历史条目
        async with get_db() as db:
            await db.execute(
                "INSERT INTO subculture_library (id, type, name, content, tags, source_package_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("hist-001", "style", "历史条目", '{"entries": []}', "[]", None),
            )
            await db.commit()

        # 查询该条目，source_doc_file 应为 NULL
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id, source_doc_file FROM subculture_library WHERE id = ?",
                ("hist-001",),
            )
        assert len(rows) == 1
        assert rows[0]["source_doc_file"] is None

    async def test_migrate_subculture_library_source_doc_existing_data(self, temp_data_dir):
        """已有数据的库执行迁移，旧数据 source_doc_file 为 NULL"""
        # 插入 3 条历史数据（source_package_id=NULL 避免外键约束）
        async with get_db() as db:
            for i in range(3):
                await db.execute(
                    "INSERT INTO subculture_library (id, type, name, content, tags, source_package_id) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (f"hist-{i:03d}", "terminology", f"旧条目{i}",
                     '{"entries": []}', "[]", None),
                )
            await db.commit()

        # 再次执行 init_db（触发迁移幂等）
        await init_db()

        # 验证旧数据 source_doc_file 均为 NULL
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id, source_doc_file FROM subculture_library WHERE id LIKE 'hist-%' ORDER BY id"
            )
        assert len(rows) == 3
        for row in rows:
            assert row["source_doc_file"] is None
