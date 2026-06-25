"""Phase 1 后端 API 集成测试 — 透明化 + 文件树 + 模板执行

覆盖任务：
- BE-ORCH-03: task/templates/{id}/execute
- BE-CTX-01: chapter context GET/PUT
- BE-CTX-02: context snapshots POST (novel级)
- BE-FILE-01: files/tree GET
- BE-FILE-02: files CRUD (POST/PUT/DELETE)
- BE-FILE-03: files move

需要 temp_data_dir + client fixture。
"""

from __future__ import annotations

import json
import uuid

import pytest


# ============================================================================
# 测试辅助 — 创建 Novel + Chapter
# ============================================================================


async def _create_novel(client) -> str:
    """通过 API 创建 Novel（含亚文化包），返回 novel_id"""
    from subculture.services.import_service import import_from_folder
    import tempfile
    from pathlib import Path

    md_dir = Path(tempfile.mkdtemp(prefix="phase1_test_"))
    (md_dir / "01_physics.md").write_text("# 灵子衰减\n\n灵压每米衰减1%。\n", encoding="utf-8")
    (md_dir / "02_char.md").write_text("# 陆之一\n\n绝灵之体。\n", encoding="utf-8")

    pkg = await import_from_folder(str(md_dir), name="phase1_test", version="0.1")

    res = await client.post(
        "/api/writing/novels",
        json={"title": "Phase1测试小说", "package_id": pkg.id},
    )
    data = res.json()
    novel_id = data.get("novel_id") or data.get("id")
    if not novel_id:
        res_list = await client.get("/api/writing/novels")
        novels = res_list.json()["novels"]
        novel_id = novels[-1]["id"]
    return novel_id


async def _create_chapter(novel_id: str, number: int = 1) -> None:
    """直接在 DB 中创建章节记录"""
    from database import get_db
    now = "2026-06-25T00:00:00Z"
    async with get_db() as db:
        await db.execute(
            "INSERT INTO chapters (id, novel_id, number, title, scene_description, "
            "characters_in_scene, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)",
            (uuid.uuid4().hex[:12], novel_id, number, f"第{number}章",
             "工厂区追猎", json.dumps(["陆之一"], ensure_ascii=False), now, now),
        )
        await db.commit()


# ============================================================================
# BE-ORCH-03: task/templates/{id}/execute
# ============================================================================


@pytest.mark.asyncio
class TestBEOrch03TemplateExecute:
    """BE-ORCH-03: 模板执行 API"""

    async def test_execute_template_not_found(self, client):
        """模板不存在时返回 404"""
        novel_id = await _create_novel(client)
        res = await client.post(
            f"/api/writing/{novel_id}/task/templates/nonexistent/execute"
        )
        assert res.status_code == 404

    async def test_execute_template_success(self, client, monkeypatch):
        """执行模板 → SSE 流式返回 task_completed 事件"""
        novel_id = await _create_novel(client)

        # 创建模板
        template_payload = {
            "name": "测试模板",
            "description": "Phase1 测试",
            "tasks_json": [
                {
                    "id": "task-1",
                    "label": "审查",
                    "agent_id": "chapter-reviewer",
                    "instruction": "审查第1章",
                    "depends_on": [],
                    "status": "pending",
                    "on_failure": "skip_continue",
                    "max_retries": 0,
                }
            ],
        }
        res_create = await client.post(
            f"/api/writing/{novel_id}/task/templates",
            json=template_payload,
        )
        assert res_create.status_code == 200
        template_id = res_create.json()["template"]["id"]

        # Mock execute_dag 避免真实 LLM 调用
        async def mock_execute_dag(*, tasks, novel_id, **kwargs):
            import json as _json
            yield f'data: {_json.dumps({"event": "task_started", "task_id": "task-1"})}\n\n'
            yield f'data: {_json.dumps({"event": "task_completed", "task_id": "task-1"})}\n\n'
            yield f'data: {_json.dumps({"event": "all_done", "total": 1, "completed": 1, "failed": 0, "skipped": 0})}\n\n'

        import engine.task_executor as te
        monkeypatch.setattr(te, "execute_dag", mock_execute_dag)

        res = await client.post(
            f"/api/writing/{novel_id}/task/templates/{template_id}/execute"
        )
        assert res.status_code == 200
        # SSE 流应包含 task_completed 和 all_done
        text = res.text
        assert "task_completed" in text
        assert "all_done" in text


# ============================================================================
# BE-CTX-01: chapter context GET/PUT
# ============================================================================


@pytest.mark.asyncio
class TestBECtx01ChapterContext:
    """BE-CTX-01: 章节上下文 GET/PUT API"""

    async def test_get_chapter_context_returns_four_layers(self, client, monkeypatch):
        """GET 返回四层上下文 + characters + rules + dimensions + full_prompt + config"""
        novel_id = await _create_novel(client)
        await _create_chapter(novel_id, 1)

        # Mock build_context 避免真实 DB 检索
        async def mock_build_context(**kwargs):
            return {
                "t0_hard": ["禁止主角开挂"],
                "t1_triggered": ["【陆之一档案】绝灵之体"],
                "t2_categorical": ["【物理】灵压衰减"],
                "t3_dynamic": ["【本章伏笔】绝灵之体暴露"],
            }

        import engine.context.builder as b
        monkeypatch.setattr(b, "build_context", mock_build_context)
        # writing_plan.py 中直接 from engine.context.builder import build_context
        import interfaces.api.v1.writing_plan as wmod
        monkeypatch.setattr(wmod, "build_context", mock_build_context)

        res = await client.get(f"/api/writing/{novel_id}/chapter/1/context")
        assert res.status_code == 200
        data = res.json()

        # 四层上下文
        assert "t0_hard" in data
        assert "t1_triggered" in data
        assert "t2_categorical" in data
        assert "t3_dynamic" in data
        assert "禁止主角开挂" in data["t0_hard"]

        # 附加字段
        assert "characters" in data
        assert "rules" in data
        assert "dimensions" in data
        assert "full_prompt" in data
        assert "config" in data

    async def test_get_chapter_context_novel_not_found(self, client):
        """Novel 不存在时返回 404"""
        res = await client.get("/api/writing/nonexistent/chapter/1/context")
        assert res.status_code == 404

    async def test_put_chapter_context_creates_config(self, client):
        """PUT 创建 chapter_context_config 记录"""
        novel_id = await _create_novel(client)
        await _create_chapter(novel_id, 1)

        config_payload = {
            "locked_items": ["item-1", "item-2"],
            "weight_overrides": {"item-1": 1.5},
            "removed_items": ["item-3"],
            "injected_rules": ["额外规则：禁止使用现代词汇"],
            "edited_items": {"item-1": "编辑后的内容"},
        }

        res = await client.put(
            f"/api/writing/{novel_id}/chapter/1/context",
            json=config_payload,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True

        # 验证 DB 中有记录
        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT * FROM chapter_context_config WHERE novel_id = ? AND chapter_num = ?",
                (novel_id, 1),
            )
            assert len(rows) == 1
            row = dict(rows[0])
            assert json.loads(row["locked_items"]) == ["item-1", "item-2"]
            assert json.loads(row["weight_overrides"]) == {"item-1": 1.5}
            assert json.loads(row["removed_items"]) == ["item-3"]
            assert json.loads(row["injected_rules"]) == ["额外规则：禁止使用现代词汇"]
            assert json.loads(row["edited_items"]) == {"item-1": "编辑后的内容"}

    async def test_put_chapter_context_updates_existing(self, client):
        """PUT 已有配置时更新而非重复插入"""
        novel_id = await _create_novel(client)
        await _create_chapter(novel_id, 1)

        payload1 = {"locked_items": ["a"], "weight_overrides": {},
                    "removed_items": [], "injected_rules": [], "edited_items": {}}
        payload2 = {"locked_items": ["b"], "weight_overrides": {},
                    "removed_items": [], "injected_rules": [], "edited_items": {}}

        await client.put(f"/api/writing/{novel_id}/chapter/1/context", json=payload1)
        await client.put(f"/api/writing/{novel_id}/chapter/1/context", json=payload2)

        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT * FROM chapter_context_config WHERE novel_id = ? AND chapter_num = ?",
                (novel_id, 1),
            )
            assert len(rows) == 1  # UPSERT，不重复
            assert json.loads(dict(rows[0])["locked_items"]) == ["b"]


# ============================================================================
# BE-CTX-02: context snapshots POST (novel级)
# ============================================================================


@pytest.mark.asyncio
class TestBECtx02ContextSnapshots:
    """BE-CTX-02: 上下文快照 novel 级 POST API"""

    async def test_post_novel_level_snapshot(self, client):
        """POST /context/snapshots 保存 novel 级快照"""
        novel_id = await _create_novel(client)

        snapshot_payload = {
            "name": "第一版快照",
            "snapshot_data": {
                "t0_hard": ["规则1"],
                "characters": ["陆之一"],
            },
            "chapter_num": 1,
        }

        res = await client.post(
            f"/api/writing/{novel_id}/context/snapshots",
            json=snapshot_payload,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert "snapshot_id" in data

    async def test_list_snapshots_includes_novel_level(self, client):
        """GET /context/snapshots 列表包含 novel 级快照"""
        novel_id = await _create_novel(client)

        # 先创建一个快照
        await client.post(
            f"/api/writing/{novel_id}/context/snapshots",
            json={"name": "列表测试", "snapshot_data": {"key": "val"}},
        )

        res = await client.get(f"/api/writing/{novel_id}/context/snapshots")
        assert res.status_code == 200
        data = res.json()
        assert "snapshots" in data
        assert len(data["snapshots"]) >= 1
        # 验证快照有 name 和 snapshot_data 字段
        snap = data["snapshots"][0]
        assert "name" in snap or "label" in snap


# ============================================================================
# BE-FILE-01: files/tree GET
# ============================================================================


@pytest.mark.asyncio
class TestBEFile01FileTreeGet:
    """BE-FILE-01: 文件树 GET API"""

    async def test_get_file_tree_empty(self, client):
        """无文件时返回空树"""
        novel_id = await _create_novel(client)
        res = await client.get(f"/api/writing/{novel_id}/files/tree")
        assert res.status_code == 200
        data = res.json()
        assert data["tree"] == []

    async def test_get_file_tree_with_nodes(self, client):
        """有文件节点时返回树状结构"""
        novel_id = await _create_novel(client)

        # 直接在 DB 插入节点
        from database import get_db
        async with get_db() as db:
            # 根文件夹
            await db.execute(
                "INSERT INTO file_tree (id, novel_id, parent_id, name, type, folder_type, sort_order) "
                "VALUES (?, ?, NULL, '构思阶段', 'folder', 'stage', 0)",
                ("folder-1", novel_id),
            )
            # 子文件
            await db.execute(
                "INSERT INTO file_tree (id, novel_id, parent_id, name, type, file_ref, sort_order) "
                "VALUES (?, ?, ?, '大纲文档', 'file', 'doc-1', 0)",
                ("file-1", novel_id, "folder-1"),
            )
            await db.commit()

        res = await client.get(f"/api/writing/{novel_id}/files/tree")
        assert res.status_code == 200
        tree = res.json()["tree"]
        assert len(tree) == 1
        assert tree[0]["id"] == "folder-1"
        assert tree[0]["type"] == "folder"
        assert tree[0]["folder_type"] == "stage"
        assert len(tree[0]["children"]) == 1
        assert tree[0]["children"][0]["id"] == "file-1"
        assert tree[0]["children"][0]["type"] == "file"

    async def test_get_file_tree_novel_not_found(self, client):
        """Novel 不存在时返回 404"""
        res = await client.get("/api/writing/nonexistent/files/tree")
        assert res.status_code == 404


# ============================================================================
# BE-FILE-02: files CRUD
# ============================================================================


@pytest.mark.asyncio
class TestBEFile02FileTreeCRUD:
    """BE-FILE-02: 文件树 CRUD API"""

    async def test_create_file_node(self, client):
        """POST 创建文件节点"""
        novel_id = await _create_novel(client)
        res = await client.post(
            f"/api/writing/{novel_id}/files",
            json={
                "name": "角色档案",
                "type": "folder",
                "folder_type": "category",
                "parent_id": None,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert "id" in data
        assert data["node"]["name"] == "角色档案"
        assert data["node"]["type"] == "folder"

    async def test_create_file_node_with_parent(self, client):
        """POST 在文件夹下创建子节点"""
        novel_id = await _create_novel(client)
        # 先创建文件夹
        res_folder = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "大纲", "type": "folder", "parent_id": None},
        )
        folder_id = res_folder.json()["id"]

        # 创建子文件
        res = await client.post(
            f"/api/writing/{novel_id}/files",
            json={
                "name": "第一卷大纲",
                "type": "file",
                "parent_id": folder_id,
                "file_ref": "outline-v1",
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["node"]["parent_id"] == folder_id
        assert data["node"]["file_ref"] == "outline-v1"

    async def test_update_file_node(self, client):
        """PUT 更新文件节点"""
        novel_id = await _create_novel(client)
        res_create = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "旧名称", "type": "file", "parent_id": None},
        )
        node_id = res_create.json()["id"]

        res = await client.put(
            f"/api/writing/{novel_id}/files/{node_id}",
            json={"name": "新名称", "status": "completed"},
        )
        assert res.status_code == 200
        assert res.json()["success"] is True

    async def test_delete_file_node(self, client):
        """DELETE 删除文件节点"""
        novel_id = await _create_novel(client)
        res_create = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "待删除", "type": "file", "parent_id": None},
        )
        node_id = res_create.json()["id"]

        res = await client.delete(f"/api/writing/{novel_id}/files/{node_id}")
        assert res.status_code == 200
        assert res.json()["success"] is True

        # 验证已删除
        res_tree = await client.get(f"/api/writing/{novel_id}/files/tree")
        tree = res_tree.json()["tree"]
        assert all(n["id"] != node_id for n in tree)

    async def test_delete_folder_cascades_children(self, client):
        """DELETE 文件夹时级联删除子节点"""
        novel_id = await _create_novel(client)
        res_folder = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "父文件夹", "type": "folder", "parent_id": None},
        )
        folder_id = res_folder.json()["id"]

        await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "子文件", "type": "file", "parent_id": folder_id},
        )

        res = await client.delete(f"/api/writing/{novel_id}/files/{folder_id}")
        assert res.status_code == 200

        # 子文件也应被删除
        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id FROM file_tree WHERE novel_id = ?", (novel_id,)
            )
            assert len(rows) == 0

    async def test_update_nonexistent_node_404(self, client):
        """PUT 不存在的节点返回 404"""
        novel_id = await _create_novel(client)
        res = await client.put(
            f"/api/writing/{novel_id}/files/nonexistent",
            json={"name": "test"},
        )
        assert res.status_code == 404


# ============================================================================
# BE-FILE-03: files move
# ============================================================================


@pytest.mark.asyncio
class TestBEFile03FileMove:
    """BE-FILE-03: 文件移动 API"""

    async def test_move_file_to_new_parent(self, client):
        """POST /files/{id}/move 将文件移到新父节点"""
        novel_id = await _create_novel(client)

        # 创建两个文件夹
        res_f1 = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "文件夹A", "type": "folder", "parent_id": None},
        )
        folder_a = res_f1.json()["id"]

        res_f2 = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "文件夹B", "type": "folder", "parent_id": None},
        )
        folder_b = res_f2.json()["id"]

        # 在文件夹A下创建文件
        res_file = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "移动文件", "type": "file", "parent_id": folder_a},
        )
        file_id = res_file.json()["id"]

        # 移动到文件夹B
        res = await client.post(
            f"/api/writing/{novel_id}/files/{file_id}/move",
            json={"parent_id": folder_b},
        )
        assert res.status_code == 200
        assert res.json()["success"] is True

        # 验证 parent_id 已更新
        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT parent_id FROM file_tree WHERE id = ?", (file_id,)
            )
            assert dict(rows[0])["parent_id"] == folder_b

    async def test_move_to_root(self, client):
        """POST /files/{id}/move 移到根节点（parent_id=null）"""
        novel_id = await _create_novel(client)

        res_folder = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "文件夹", "type": "folder", "parent_id": None},
        )
        folder_id = res_folder.json()["id"]

        res_file = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "子文件", "type": "file", "parent_id": folder_id},
        )
        file_id = res_file.json()["id"]

        res = await client.post(
            f"/api/writing/{novel_id}/files/{file_id}/move",
            json={"parent_id": None},
        )
        assert res.status_code == 200

    async def test_move_nonexistent_file_404(self, client):
        """移动不存在的文件返回 404"""
        novel_id = await _create_novel(client)
        res = await client.post(
            f"/api/writing/{novel_id}/files/nonexistent/move",
            json={"parent_id": None},
        )
        assert res.status_code == 404

    async def test_move_to_nonexistent_parent_404(self, client):
        """移动到不存在的父节点返回 404"""
        novel_id = await _create_novel(client)
        res_file = await client.post(
            f"/api/writing/{novel_id}/files",
            json={"name": "文件", "type": "file", "parent_id": None},
        )
        file_id = res_file.json()["id"]

        res = await client.post(
            f"/api/writing/{novel_id}/files/{file_id}/move",
            json={"parent_id": "nonexistent-parent"},
        )
        assert res.status_code == 404
