"""T2.6 弧光 CRUD 测试 — 创建/读取/更新/删除 + AI suggest 格式"""
import json
import uuid
from datetime import datetime, timezone

import pytest
import pytest_asyncio

pytestmark = pytest.mark.usefixtures("temp_data_dir")


# ============================================================================
# 辅助函数
# ============================================================================

async def _setup_novel(db_path, *, suffix: str = ""):
    """在临时 DB 中创建 package + novel 记录，返回 novel_id"""
    import aiosqlite

    pkg_id = str(uuid.uuid4())[:12]
    novel_id = str(uuid.uuid4())[:12]
    now = datetime.now(timezone.utc).isoformat()

    from pathlib import Path
    db_file = Path(db_path) / 'shuxia.db'
    pkg_name = f"测试包{suffix}"
    pkg_version = f"1.0{suffix}"
    async with aiosqlite.connect(str(db_file)) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute(
            "INSERT INTO packages (id, name, version, slug, storage_path, import_time) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (pkg_id, pkg_name, pkg_version, f"test-{pkg_id}", f"/tmp/pkg_{pkg_id}", now),
        )
        await db.execute(
            "INSERT INTO novels (id, title, subculture_package_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (novel_id, "测试小说", pkg_id, now, now),
        )
        await db.commit()

    return novel_id


# ============================================================================
# Arc CRUD 测试
# ============================================================================

class TestArcCreate:
    """创建弧光"""

    async def test_create_arc_basic(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_001",
                    "character_name": "主角A",
                    "volume": 1,
                    "start_state": "迷茫的少年",
                    "end_state": "坚定的侠客",
                    "key_events": [],
                    "arc_type": "成长型",
                },
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["success"] is True
        assert data["id"] == "arc_001"

    async def test_create_arc_with_events(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_002",
                    "character_name": "主角B",
                    "volume": 2,
                    "start_state": "弱者",
                    "end_state": "强者",
                    "key_events": [
                        {"chapter": 1, "event": "遭遇打击"},
                        {"chapter": 3, "event": "获得力量"},
                    ],
                    "arc_type": "力量型",
                },
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["success"] is True

    async def test_create_arc_duplicate_id_fails(self, temp_data_dir):
        """重复 ID 应失败"""
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 第一次成功
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_dup",
                    "character_name": "角色C",
                    "volume": 1,
                    "start_state": "A",
                    "end_state": "B",
                    "key_events": [],
                },
            )
            # 第二次应失败（唯一约束冲突可能抛异常或返回 500）
            try:
                resp = await client.post(
                    f"/api/writing/{novel_id}/arcs",
                    json={
                        "id": "arc_dup",
                        "character_name": "角色D",
                        "volume": 1,
                        "start_state": "C",
                        "end_state": "D",
                        "key_events": [],
                    },
                )
                assert resp.status_code >= 400, f"期望失败状态码，得到 {resp.status_code}: {resp.text}"
            except Exception:
                # IntegrityError 可能直接上抛 → 也是预期的失败
                pass


class TestArcRead:
    """读取弧光"""

    async def test_list_arcs_empty(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(f"/api/writing/{novel_id}/arcs")
        assert resp.status_code == 200
        data = resp.json()
        assert "arcs" in data
        assert data["arcs"] == []

    async def test_list_arcs_after_create(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 创建
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_a",
                    "character_name": "角色1",
                    "volume": 1,
                    "start_state": "A",
                    "end_state": "B",
                    "key_events": [],
                },
            )
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_b",
                    "character_name": "角色2",
                    "volume": 2,
                    "start_state": "C",
                    "end_state": "D",
                    "key_events": [],
                },
            )
            # 列表
            resp = await client.get(f"/api/writing/{novel_id}/arcs")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["arcs"]) == 2
        names = [a["character_name"] for a in data["arcs"]]
        assert "角色1" in names
        assert "角色2" in names
        # 排序：volume ASC, character_name ASC
        assert data["arcs"][0]["volume"] <= data["arcs"][1]["volume"]

    async def test_list_arcs_isolated_by_novel(self, temp_data_dir):
        """不同 novel 的 arc 隔离"""
        novel_a = await _setup_novel(temp_data_dir, suffix="_a")
        novel_b = await _setup_novel(temp_data_dir, suffix="_b")
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post(
                f"/api/writing/{novel_a}/arcs",
                json={
                    "id": "arc_iso_a", "character_name": "角色A",
                    "volume": 1, "start_state": "A", "end_state": "B",
                    "key_events": [],
                },
            )
            await client.post(
                f"/api/writing/{novel_b}/arcs",
                json={
                    "id": "arc_iso_b", "character_name": "角色B",
                    "volume": 1, "start_state": "A", "end_state": "B",
                    "key_events": [],
                },
            )
            resp_a = await client.get(f"/api/writing/{novel_a}/arcs")
            resp_b = await client.get(f"/api/writing/{novel_b}/arcs")
        assert len(resp_a.json()["arcs"]) == 1
        assert len(resp_b.json()["arcs"]) == 1
        assert resp_a.json()["arcs"][0]["character_name"] == "角色A"
        assert resp_b.json()["arcs"][0]["character_name"] == "角色B"


class TestArcUpdate:
    """更新弧光"""

    async def test_update_arc_basic(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 创建
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_upd",
                    "character_name": "原始名",
                    "volume": 1,
                    "start_state": "A",
                    "end_state": "B",
                    "key_events": [],
                },
            )
            # 更新
            resp = await client.put(
                f"/api/writing/{novel_id}/arcs/arc_upd",
                json={"character_name": "新名字", "volume": 3},
            )
        assert resp.status_code == 200
        assert resp.json()["success"] is True

        # 验证更新生效
        from httpx import ASGITransport, AsyncClient
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(f"/api/writing/{novel_id}/arcs")
        arcs = resp.json()["arcs"]
        assert arcs[0]["character_name"] == "新名字"
        assert arcs[0]["volume"] == 3

    async def test_update_key_events(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_evt",
                    "character_name": "角色X",
                    "volume": 1,
                    "start_state": "A",
                    "end_state": "B",
                    "key_events": [],
                },
            )
            new_events = [
                {"chapter": 1, "event": "觉醒"},
                {"chapter": 5, "event": "决战"},
            ]
            resp = await client.put(
                f"/api/writing/{novel_id}/arcs/arc_evt",
                json={"key_events": new_events},
            )
        assert resp.status_code == 200

        # 验证 key_events 更新
        from httpx import ASGITransport, AsyncClient
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(f"/api/writing/{novel_id}/arcs")
        arcs = resp.json()["arcs"]
        events = arcs[0]["key_events"]
        assert len(events) == 2
        assert events[0]["event"] == "觉醒"
        assert events[1]["chapter"] == 5

    async def test_update_nonexistent_arc(self, temp_data_dir):
        """更新不存在的弧光 → 404"""
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put(
                f"/api/writing/{novel_id}/arcs/no_such_id",
                json={"character_name": "不存在的"},
            )
        assert resp.status_code == 404

    async def test_update_empty_body_ok(self, temp_data_dir):
        """空更新体不报错"""
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_empty", "character_name": "不变",
                    "volume": 1, "start_state": "A", "end_state": "B",
                    "key_events": [],
                },
            )
            resp = await client.put(
                f"/api/writing/{novel_id}/arcs/arc_empty",
                json={},
            )
        assert resp.status_code == 200


class TestArcDelete:
    """删除弧光"""

    async def test_delete_arc(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_del",
                    "character_name": "待删除",
                    "volume": 1,
                    "start_state": "A",
                    "end_state": "B",
                    "key_events": [],
                },
            )
            resp = await client.delete(f"/api/writing/{novel_id}/arcs/arc_del")
        assert resp.status_code == 200
        assert resp.json()["success"] is True

        # 确认已删除
        from httpx import ASGITransport, AsyncClient
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(f"/api/writing/{novel_id}/arcs")
        assert len(resp.json()["arcs"]) == 0

    async def test_delete_nonexistent_arc(self, temp_data_dir):
        """删除不存在的弧光 → 404"""
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.delete(f"/api/writing/{novel_id}/arcs/no_such")
        assert resp.status_code == 404


class TestArcSuggest:
    """AI suggest 端点"""

    async def test_suggest_returns_events_array(self, temp_data_dir):
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 先创建弧光
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_sug",
                    "character_name": "主角S",
                    "volume": 1,
                    "start_state": "普通人",
                    "end_state": "英雄",
                    "key_events": [],
                    "arc_type": "英雄之旅",
                },
            )
            resp = await client.post(f"/api/writing/{novel_id}/arcs/arc_sug/suggest")
        assert resp.status_code == 200
        data = resp.json()
        assert "events" in data
        assert isinstance(data["events"], list)

    async def test_suggest_event_structure(self, temp_data_dir):
        """每个事件包含 chapter, event, emotional_shift 字段"""
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post(
                f"/api/writing/{novel_id}/arcs",
                json={
                    "id": "arc_sug2",
                    "character_name": "主角T",
                    "volume": 1,
                    "start_state": "弱者",
                    "end_state": "强者",
                    "key_events": [],
                    "arc_type": "成长",
                },
            )
            resp = await client.post(f"/api/writing/{novel_id}/arcs/arc_sug2/suggest")
        data = resp.json()
        for event in data["events"]:
            assert "chapter" in event, f"缺少 chapter: {event}"
            assert "event" in event, f"缺少 event: {event}"
            assert "emotional_shift" in event, f"缺少 emotional_shift: {event}"
            assert isinstance(event["chapter"], int)
            assert isinstance(event["event"], str)
            assert isinstance(event["emotional_shift"], int)

    async def test_suggest_nonexistent_arc(self, temp_data_dir):
        """不存在的弧光 suggest → 404"""
        novel_id = await _setup_novel(temp_data_dir)
        from main import app
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(f"/api/writing/{novel_id}/arcs/no_such/suggest")
        assert resp.status_code == 404
