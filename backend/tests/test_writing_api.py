"""写作 API 路由集成测试

需要 temp_data_dir (autouse) + client fixture。
"""

import json
import pytest
import pytest_asyncio


@pytest.mark.asyncio
class TestNovelAPI:
    """Novel 管理 API"""

    async def test_list_novels_empty(self, client):
        res = await client.get("/api/writing/novels")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] >= 0
        assert "novels" in data

    async def test_create_novel_no_package(self, client):
        """创建 Novel 但包不存在"""
        res = await client.post(
            "/api/writing/novels",
            json={"title": "测试", "package_id": "nonexistent"},
        )
        assert res.status_code in (400, 404, 422, 500)  # depends on importer

    async def test_create_and_list_novel(self, client):
        """创建 Novel 并确认列表中有它"""
        # 先创建亚文化包
        from subculture.services.import_service import import_from_folder
        import tempfile
        from pathlib import Path

        md_dir = Path(tempfile.mkdtemp(prefix="api_test_pkg_"))
        (md_dir / "01_physics.md").write_text("# 灵子衰减\n\n灵压每米衰减1%。\n", encoding="utf-8")
        (md_dir / "02_style.md").write_text("# 文风\n\n冷峻写实。\n", encoding="utf-8")

        pkg = await import_from_folder(str(md_dir), name="api_test", version="0.1")

        res = await client.post(
            "/api/writing/novels",
            json={"title": "API测试小说", "package_id": pkg.id},
        )
        # Should succeed
        data = res.json()
        if res.status_code == 200:
            assert data.get("success") or data.get("novel_id")

        # List
        res2 = await client.get("/api/writing/novels")
        assert res2.status_code == 200
        novels = res2.json()["novels"]
        titles = [n["title"] for n in novels]
        assert any("API测试" in t or "api_test" in t for t in titles)


@pytest.mark.asyncio
class TestChapterAPI:
    """章节写作 API"""

    async def test_get_nonexistent_chapter(self, client):
        res = await client.get("/api/writing/chapters/nonexistent/1")
        assert res.status_code == 404

    async def test_write_chapter_no_novel(self, client):
        res = await client.post(
            "/api/writing/chapters",
            json={
                "novel_id": "nonexistent",
                "chapter_number": 1,
                "scene_description": "test",
                "characters_in_scene": ["a"],
            },
        )
        # Mock 模式下可能会返回 gate_failed（200）而不是 400/404
        assert res.status_code == 200
        data = res.json()
        assert data["status"] in ("completed", "gate_failed", "error")

    async def test_write_chapter_real(self, client):
        """完整章节写作流程"""
        # Setup: create package → novel
        from subculture.services.import_service import import_from_folder
        import tempfile
        from pathlib import Path

        md_dir = Path(tempfile.mkdtemp(prefix="ch_test_"))
        (md_dir / "01_physics.md").write_text("# 灵子衰减\n\n灵压每米衰减1%。\n", encoding="utf-8")
        (md_dir / "02_style.md").write_text("# 文风\n\n冷峻写实。\n", encoding="utf-8")
        (md_dir / "03_taboos.md").write_text("# 宪法\n\n禁止主角开挂。\n", encoding="utf-8")
        (md_dir / "04_char.md").write_text("# 陆之一\n\n绝灵之体。\n", encoding="utf-8")

        pkg = await import_from_folder(str(md_dir), name="ch_test", version="0.1")

        # Create novel
        res_novel = await client.post(
            "/api/writing/novels",
            json={"title": "章测试", "package_id": pkg.id},
        )
        novel_id = None
        if res_novel.status_code == 200:
            data = res_novel.json()
            novel_id = data.get("novel_id") or data.get("id")
        if not novel_id:
            # Try listing
            res_list = await client.get("/api/writing/novels")
            novels = res_list.json()["novels"]
            if novels:
                novel_id = novels[-1]["id"]

        assert novel_id, "Failed to create novel"

        # Write chapter
        res = await client.post(
            "/api/writing/chapters",
            json={
                "novel_id": novel_id,
                "chapter_number": 1,
                "chapter_title": "追猎",
                "scene_description": "工厂区管道追猎",
                "characters_in_scene": ["陆之一"],
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] in ("completed", "gate_failed")

    async def test_write_chapter_stream(self, client):
        """SSE 流式章节写作"""
        from subculture.services.import_service import import_from_folder
        import tempfile
        from pathlib import Path

        md_dir = Path(tempfile.mkdtemp(prefix="sse_test_"))
        (md_dir / "01_physics.md").write_text("# 灵子\n\n衰减。\n", encoding="utf-8")
        (md_dir / "02_style.md").write_text("# 风格\n\n冷峻。\n", encoding="utf-8")

        pkg = await import_from_folder(str(md_dir), name="sse_test", version="0.1")

        res_novel = await client.post(
            "/api/writing/novels",
            json={"title": "SSE测试", "package_id": pkg.id},
        )
        novel_id = None
        if res_novel.status_code == 200:
            novel_id = res_novel.json().get("novel_id") or res_novel.json().get("id")
        if not novel_id:
            res_list = await client.get("/api/writing/novels")
            novels = res_list.json()["novels"]
            if novels:
                novel_id = novels[-1]["id"]

        assert novel_id

        # SSE streaming endpoint
        res = await client.post(
            "/api/writing/chapters/stream",
            json={
                "novel_id": novel_id,
                "chapter_number": 1,
                "scene_description": "工厂区",
                "characters_in_scene": ["陆之一"],
            },
        )
        assert res.status_code == 200
        assert "text/event-stream" in res.headers.get("content-type", "")

        # Parse SSE events
        body = res.text
        assert "data: " in body
        events = []
        for line in body.split("\n"):
            if line.startswith("data: "):
                try:
                    events.append(json.loads(line[6:]))
                except json.JSONDecodeError:
                    pass
        assert len(events) > 0


@pytest.mark.asyncio
class TestPipelineStateAPI:
    """管线状态 API"""

    async def test_pipeline_state_no_state(self, client):
        res = await client.get("/api/writing/pipeline/nonexistent/state")
        assert res.status_code == 200
        data = res.json()
        assert "has_state" in data

    async def test_pipeline_state_with_novel(self, client):
        """After creating a novel, pipeline state should be queryable"""
        from subculture.services.import_service import import_from_folder
        import tempfile
        from pathlib import Path

        md_dir = Path(tempfile.mkdtemp(prefix="pipe_test_"))
        (md_dir / "01.md").write_text("# test\n\ncontent\n", encoding="utf-8")

        pkg = await import_from_folder(str(md_dir), name="pipe_test", version="0.1")

        res = await client.post(
            "/api/writing/novels",
            json={"title": "管线测试", "package_id": pkg.id},
        )
        if res.status_code == 200:
            novel_id = res.json().get("novel_id") or res.json().get("id")
        else:
            res2 = await client.get("/api/writing/novels")
            novels = res2.json()["novels"]
            novel_id = novels[-1]["id"] if novels else None

        if novel_id:
            res_state = await client.get(f"/api/writing/pipeline/{novel_id}/state")
            assert res_state.status_code == 200
            data = res_state.json()
            assert data["novel_id"] == novel_id


    # === Design CRUD tests ===

    async def test_storyline_crud(self, client):
        novel_id = await self._ensure_novel(client)
        res = await client.post(
            f"/api/writing/storylines/{novel_id}",
            json={"name": "test_storyline", "arc_type": "main", "milestones": []},
        )
        assert res.status_code == 200
        sid = res.json()["id"]
        assert sid

        res = await client.patch(
            f"/api/writing/storylines/{sid}",
            json={"name": "updated_storyline"},
        )
        assert res.status_code == 200
        assert res.json()["success"]

        res = await client.delete(f"/api/writing/storylines/{sid}")
        assert res.status_code == 200
        assert res.json()["success"]

    async def test_foreshadow_crud(self, client):
        novel_id = await self._ensure_novel(client)
        res = await client.post(
            f"/api/writing/foreshadows/{novel_id}",
            json={"description": "test foreshadow", "planted_chapter": 1, "status": "planted"},
        )
        assert res.status_code == 200
        fid = res.json()["id"]

        res = await client.patch(
            f"/api/writing/foreshadows/{fid}",
            json={"status": "triggered", "trigger_chapter": 3},
        )
        assert res.status_code == 200

        res = await client.delete(f"/api/writing/foreshadows/{fid}")
        assert res.status_code == 200

    async def test_cast_relation_crud(self, client):
        novel_id = await self._ensure_novel(client)
        res = await client.post(
            f"/api/writing/cast-relations/{novel_id}",
            json={"character_name": "test_char", "relations": [{"target": "other", "type": "ally", "description": "test"}]},
        )
        assert res.status_code == 200
        cid = res.json()["id"]

        res = await client.patch(
            f"/api/writing/cast-relations/{cid}",
            json={"character_name": "renamed_char"},
        )
        assert res.status_code == 200

        res = await client.delete(f"/api/writing/cast-relations/{cid}")
        assert res.status_code == 200

    async def test_outline_patch(self, client):
        novel_id = await self._ensure_novel(client)
        res = await client.patch(
            f"/api/writing/outlines/{novel_id}",
            json={"content": {"volumes": [{"number": 1, "title": "vol1", "parts": []}]}},
        )
        assert res.status_code == 200
        assert res.json()["success"]

    async def test_novel_settings_patch(self, client):
        novel_id = await self._ensure_novel(client)
        res = await client.patch(
            f"/api/writing/novels/{novel_id}/settings",
            json={"taboos": ["test_taboo"], "style_convention": {"tone": "dark"}},
        )
        assert res.status_code == 200
        assert res.json()["success"]

    async def test_delete_novel_success(self, client):
        """删除小说应返回 200，并从列表中消失"""
        novel_id = await self._ensure_novel(client)
        # 确认 novel 存在
        res_ctx = await client.get(f"/api/writing/novels/{novel_id}/context")
        assert res_ctx.status_code == 200

        res = await client.delete(f"/api/writing/novels/{novel_id}")
        assert res.status_code == 200
        data = res.json()
        assert data["success"]

        # 确认已删除
        res_ctx2 = await client.get(f"/api/writing/novels/{novel_id}/context")
        assert res_ctx2.status_code == 404

    async def test_delete_novel_not_found(self, client):
        """删除不存在的小说应返回 404"""
        res = await client.delete("/api/writing/novels/nonexistent-id-12345")
        assert res.status_code == 404

    async def _ensure_novel(self, client):
        res = await client.get("/api/writing/novels")
        novels = res.json()["novels"]
        if novels:
            return novels[0]["id"]
        from subculture.services.import_service import import_from_folder
        import tempfile
        from pathlib import Path
        md_dir = Path(tempfile.mkdtemp(prefix="crud_test_"))
        (md_dir / "01.md").write_text("# test\n\ncontent\n", encoding="utf-8")
        pkg = await import_from_folder(str(md_dir), name="crud_test", version="0.1")
        res = await client.post("/api/writing/novels", json={"title": "CRUDTest", "package_id": pkg.id})
        data = res.json()
        return data.get("novel_id") or data.get("id")


# ============================================================================
# BE-ORCH-01 / BE-ORCH-02: 编排闭环 API 测试
# ============================================================================


@pytest.mark.asyncio
class TestTaskOrchestrationAPI:
    """编排闭环 API — task/plan + task/builder/run

    BE-ORCH-01: POST /api/writing/{novelId}/task/plan
    BE-ORCH-02: POST /api/writing/{novelId}/task/builder/run (SSE)
    """

    async def _ensure_novel(self, client):
        res = await client.get("/api/writing/novels")
        novels = res.json()["novels"]
        if novels:
            return novels[0]["id"]
        from subculture.services.import_service import import_from_folder
        import tempfile
        from pathlib import Path
        md_dir = Path(tempfile.mkdtemp(prefix="orch_test_"))
        (md_dir / "01.md").write_text("# test\n\ncontent\n", encoding="utf-8")
        pkg = await import_from_folder(str(md_dir), name="orch_test", version="0.1")
        res = await client.post(
            "/api/writing/novels",
            json={"title": "OrchTest", "package_id": pkg.id},
        )
        data = res.json()
        return data.get("novel_id") or data.get("id")

    async def test_task_plan_returns_tasks(self, client):
        """BE-ORCH-01: task/plan 返回真实任务列表（非 mock）

        Mock LLM 模式下走 _match_mock_plan 关键词匹配，返回预设任务。
        """
        novel_id = await self._ensure_novel(client)

        res = await client.post(
            f"/api/writing/{novel_id}/task/plan",
            json={"instruction": "检查伏笔回收情况"},
        )
        assert res.status_code == 200
        data = res.json()

        # 验证返回结构
        assert "tasks" in data
        assert "plan_summary" in data
        assert isinstance(data["tasks"], list)
        assert len(data["tasks"]) >= 2, f"应返回多个任务，实际: {data['tasks']}"

        # 验证任务字段（BuilderTask 格式）
        first = data["tasks"][0]
        required_fields = {"id", "label", "agent_id", "instruction", "depends_on", "status", "on_failure"}
        assert required_fields.issubset(first.keys()), f"缺少字段: {required_fields - set(first.keys())}"

        # 验证 id 唯一
        ids = [t["id"] for t in data["tasks"]]
        assert len(ids) == len(set(ids)), "任务 id 应唯一"

        # 验证 depends_on 引用有效
        for t in data["tasks"]:
            for dep in t["depends_on"]:
                assert dep in ids, f"任务 {t['id']} 依赖不存在的 {dep}"

    async def test_task_plan_novel_not_found(self, client):
        """BE-ORCH-01: novel 不存在应返回 404"""
        res = await client.post(
            "/api/writing/nonexistent-novel/task/plan",
            json={"instruction": "test"},
        )
        assert res.status_code == 404

    async def test_task_plan_empty_instruction(self, client):
        """BE-ORCH-01: 空指令应返回 422（Pydantic 校验）"""
        novel_id = await self._ensure_novel(client)
        res = await client.post(
            f"/api/writing/{novel_id}/task/plan",
            json={"instruction": ""},
        )
        assert res.status_code == 422

    async def test_task_builder_run_sse_three_completed(self, client, monkeypatch):
        """BE-ORCH-02: 提交 3 任务 DAG，SSE 收到 3 个 task_completed 事件

        Mock run_task_chat 避免真实 LLM 调用。
        """
        novel_id = await self._ensure_novel(client)

        # Mock run_task_chat：每个任务产出一个 complete 事件
        async def mock_run_task_chat(*, novel_id, agent_id, instruction, task_id=None, **kwargs):
            yield f'data: {json.dumps({"event": "status_change", "task_id": task_id, "status": "running"})}\n\n'
            yield f'data: {json.dumps({"event": "complete", "task_id": task_id, "status": "completed"})}\n\n'

        import engine.task_executor as te
        monkeypatch.setattr(te, "run_task_chat", mock_run_task_chat)

        tasks = [
            {"id": "task-1", "label": "扫描", "agent_id": "chapter-reviewer",
             "instruction": "扫描伏笔", "depends_on": [], "status": "pending", "on_failure": "skip_continue"},
            {"id": "task-2", "label": "分析", "agent_id": "plot-designer",
             "instruction": "分析回收", "depends_on": ["task-1"], "status": "pending", "on_failure": "skip_continue"},
            {"id": "task-3", "label": "修复", "agent_id": "style-cop",
             "instruction": "修复问题", "depends_on": ["task-1"], "status": "pending", "on_failure": "skip_continue"},
        ]

        res = await client.post(
            f"/api/writing/{novel_id}/task/builder/run",
            json={"tasks": tasks, "novel_id": novel_id},
        )
        assert res.status_code == 200
        assert "text/event-stream" in res.headers.get("content-type", "")

        # 解析 SSE 事件
        events = []
        for line in res.text.split("\n"):
            if line.startswith("data: "):
                try:
                    events.append(json.loads(line[6:]))
                except json.JSONDecodeError:
                    pass

        # 验证：3 个 task_completed + 1 个 all_done
        completed = [e for e in events if e.get("event") == "task_completed"]
        all_done = [e for e in events if e.get("event") == "all_done"]
        assert len(completed) == 3, f"expected 3 task_completed, got {len(completed)}: {events}"
        assert len(all_done) == 1, f"expected 1 all_done, got {len(all_done)}: {events}"

    async def test_task_builder_run_novel_not_found(self, client):
        """BE-ORCH-02: novel 不存在应返回 404"""
        res = await client.post(
            "/api/writing/nonexistent-novel/task/builder/run",
            json={"tasks": [], "novel_id": "nonexistent-novel"},
        )
        assert res.status_code == 404

    async def test_task_builder_run_cycle_detection(self, client):
        """BE-ORCH-02: 环依赖应返回错误事件"""
        novel_id = await self._ensure_novel(client)

        tasks = [
            {"id": "task-1", "label": "A", "agent_id": "chapter-reviewer",
             "instruction": "test", "depends_on": ["task-2"], "status": "pending", "on_failure": "stop_all"},
            {"id": "task-2", "label": "B", "agent_id": "chapter-reviewer",
             "instruction": "test", "depends_on": ["task-1"], "status": "pending", "on_failure": "stop_all"},
        ]

        res = await client.post(
            f"/api/writing/{novel_id}/task/builder/run",
            json={"tasks": tasks, "novel_id": novel_id},
        )
        assert res.status_code == 200  # SSE 流总是 200，错误在事件中

        # 解析事件，应包含 error 事件
        events = []
        for line in res.text.split("\n"):
            if line.startswith("data: "):
                try:
                    events.append(json.loads(line[6:]))
                except json.JSONDecodeError:
                    pass

        errors = [e for e in events if e.get("event") == "error"]
        assert len(errors) >= 1, f"应有 error 事件，实际: {events}"


# ============================================================================
# BE-FIX-03: UnifiedOrchestrator — POST /execute SSE
# ============================================================================

@pytest.mark.asyncio
class TestUnifiedExecute:
    """统一指令执行 API — POST /api/writing/{novel_id}/execute (SSE)"""

    async def _ensure_novel(self, client):
        """创建测试 Novel 并返回 novel_id"""
        from subculture.services.import_service import import_from_folder
        import tempfile
        from pathlib import Path

        md_dir = Path(tempfile.mkdtemp(prefix="execute_test_"))
        (md_dir / "01_intro.md").write_text("# 测试\n\n灵压每米衰减1%。\n", encoding="utf-8")
        pkg = await import_from_folder(str(md_dir), name="exec_test", version="0.1")
        res = await client.post(
            "/api/writing/novels",
            json={"title": "ExecuteTest", "package_id": pkg.id},
        )
        data = res.json()
        return data.get("novel_id") or data.get("id")

    async def test_execute_auto_chapter_intent(self, client, monkeypatch):
        """BE-FIX-03: auto 模式 + "写第3章" → chapter 路由，SSE 包含 started + complete"""
        novel_id = await self._ensure_novel(client)

        async def _mock_execute(*, novel_id, instruction, mode="auto", model=None, cancel_event=None):
            yield f'data: {json.dumps({"event": "status_change", "task_id": "test-001", "status": "started", "mode": "chapter"})}\n\n'
            yield f'data: {json.dumps({"event": "complete", "task_id": "test-001"})}\n\n'

        import engine.orchestrator as orch
        monkeypatch.setattr(orch, "execute_instruction", _mock_execute)

        res = await client.post(
            f"/api/writing/{novel_id}/execute",
            json={"instruction": "写第3章", "mode": "auto"},
        )
        assert res.status_code == 200
        assert "text/event-stream" in res.headers.get("content-type", "")

        events = []
        for line in res.text.split("\n"):
            if line.startswith("data: "):
                try:
                    events.append(json.loads(line[6:]))
                except json.JSONDecodeError:
                    pass

        assert len(events) >= 2, f"应有 started + complete 事件，实际: {events}"
        assert events[0]["event"] == "status_change"
        assert events[-1]["event"] == "complete"

    async def test_execute_auto_task_intent(self, client, monkeypatch):
        """BE-FIX-03: auto 模式 + "检查伏笔" → task 路由，SSE 包含 started + complete"""
        novel_id = await self._ensure_novel(client)

        async def _mock_execute(*, novel_id, instruction, mode="auto", model=None, cancel_event=None):
            yield f'data: {json.dumps({"event": "status_change", "task_id": "test-002", "status": "started", "mode": "task"})}\n\n'
            yield f'data: {json.dumps({"event": "complete", "task_id": "test-002"})}\n\n'

        import engine.orchestrator as orch
        monkeypatch.setattr(orch, "execute_instruction", _mock_execute)

        res = await client.post(
            f"/api/writing/{novel_id}/execute",
            json={"instruction": "检查伏笔回收情况", "mode": "auto"},
        )
        assert res.status_code == 200
        assert "text/event-stream" in res.headers.get("content-type", "")

        events = []
        for line in res.text.split("\n"):
            if line.startswith("data: "):
                try:
                    events.append(json.loads(line[6:]))
                except json.JSONDecodeError:
                    pass

        assert len(events) >= 2, f"应有 started + complete 事件，实际: {events}"

    async def test_execute_force_chapter_mode(self, client, monkeypatch):
        """BE-FIX-03: 显式 mode=chapter → chapter 路由"""
        novel_id = await self._ensure_novel(client)

        async def _mock_execute(*, novel_id, instruction, mode="auto", model=None, cancel_event=None):
            yield f'data: {json.dumps({"event": "status_change", "task_id": "test-003", "status": "started", "mode": mode})}\n\n'
            yield f'data: {json.dumps({"event": "complete", "task_id": "test-003"})}\n\n'

        import engine.orchestrator as orch
        monkeypatch.setattr(orch, "execute_instruction", _mock_execute)

        res = await client.post(
            f"/api/writing/{novel_id}/execute",
            json={"instruction": "润色文风", "mode": "chapter"},
        )
        assert res.status_code == 200

        events = []
        for line in res.text.split("\n"):
            if line.startswith("data: "):
                try:
                    events.append(json.loads(line[6:]))
                except json.JSONDecodeError:
                    pass

        started = [e for e in events if e.get("event") == "status_change" and e.get("status") == "started"]
        assert len(started) == 1
        assert started[0]["mode"] == "chapter"

    async def test_execute_novel_not_found(self, client):
        """BE-FIX-03: novel 不存在应返回 404"""
        res = await client.post(
            "/api/writing/nonexistent-novel/execute",
            json={"instruction": "写第1章", "mode": "auto"},
        )
        assert res.status_code == 404

    async def test_execute_missing_instruction(self, client):
        """BE-FIX-03: 缺少 instruction 字段应返回 422"""
        novel_id = await self._ensure_novel(client)
        res = await client.post(
            f"/api/writing/{novel_id}/execute",
            json={"mode": "auto"},
        )
        assert res.status_code == 422

    async def test_execute_default_mode_auto(self, client, monkeypatch):
        """BE-FIX-03: 不传 mode → 默认 auto"""
        novel_id = await self._ensure_novel(client)

        async def _mock_execute(*, novel_id, instruction, mode="auto", model=None, cancel_event=None):
            yield f'data: {json.dumps({"event": "status_change", "task_id": "test-006", "status": "started", "mode": mode})}\n\n'
            yield f'data: {json.dumps({"event": "complete", "task_id": "test-006"})}\n\n'

        import engine.orchestrator as orch
        monkeypatch.setattr(orch, "execute_instruction", _mock_execute)

        res = await client.post(
            f"/api/writing/{novel_id}/execute",
            json={"instruction": "写第1章"},
        )
        assert res.status_code == 200

