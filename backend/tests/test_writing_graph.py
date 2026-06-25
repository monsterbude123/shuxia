"""章级写作图 — 路由逻辑测试 + 节点级单元测试

路由函数纯逻辑（无 DB/LLM）+ 图结构测试 + 核心节点单元测试（mock LLM）。
不跑全图 E2E（那是集成测试，走 test_writing_api.py::TestTaskOrchestrationAPI）。
"""

import json
import pytest
import pytest_asyncio

from engine.graph.chapter_writing_graph import (
    stream_chapter_writing, run_chapter_writing, build_chapter_writing_graph,
    route_after_review, route_after_gate, fanout_after_context,
)
from engine.graph.states import WriterState
from engine.graph.subculture_importer import create_novel_with_subculture

pytestmark = pytest.mark.usefixtures("temp_data_dir")


async def _fake_build_context(**kw):
    """async mock 返回预定义四层"""
    return {
        "t0_hard": ["禁止主角开挂"],
        "t1_triggered": ["陆之一"],
        "t2_categorical": ["灵子衰减定律"],
        "t3_dynamic": [],
    }


# ============================================================================
# 路由函数纯逻辑测试（不依赖 DB/Graph）
# ============================================================================


class TestRoutingLogic:
    """路由函数纯逻辑"""

    def test_route_after_review_pass(self):
        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t", "scene_description": "",
            "characters_in_scene": [], "doc_gate_result": None,
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": {"passed": True},
            "revision_count": 0, "final_draft": None, "error": None,
        }
        assert route_after_review(state) == "状态同步器"

    def test_route_after_review_fail_under_limit(self):
        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t", "scene_description": "",
            "characters_in_scene": [], "doc_gate_result": None,
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None,
            "review_result": {"passed": False}, "revision_count": 2,
            "final_draft": None, "error": None,
        }
        assert route_after_review(state) == "定向修正器"

    def test_route_after_review_fail_max_rounds(self):
        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t", "scene_description": "",
            "characters_in_scene": [], "doc_gate_result": None,
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None,
            "review_result": {"passed": False}, "revision_count": 5,
            "final_draft": None, "error": None,
        }
        assert route_after_review(state) == "升级节点"

    def test_route_after_gate_pass(self):
        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t", "scene_description": "",
            "characters_in_scene": [], "doc_gate_result": {"passed": True},
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }
        assert route_after_gate(state) == "上下文构建器"

    def test_route_after_gate_fail(self):
        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t", "scene_description": "",
            "characters_in_scene": [], "doc_gate_result": {"passed": False},
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }
        from langgraph.graph import END
        assert route_after_gate(state) == END

    def test_fanout_after_context(self):
        from langgraph.types import Send

        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t", "scene_description": "",
            "characters_in_scene": [], "doc_gate_result": None,
            "context_layers": {"t0_hard": []}, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }
        sends = fanout_after_context(state)
        assert len(sends) == 3
        nodes = {s.node for s in sends}
        assert nodes == {"文风分析师", "节拍规划师", "伏笔推进器"}


class TestGraphBuild:
    """Graph 编译测试"""

    def test_build_graph_does_not_raise(self):
        graph = build_chapter_writing_graph()
        assert graph is not None

    def test_graph_has_all_nodes(self):
        graph = build_chapter_writing_graph()
        from langgraph.checkpoint.memory import InMemorySaver
        compiled = graph.compile(checkpointer=InMemorySaver())
        node_names = set(compiled.get_graph().nodes.keys())
        expected = {
            "文档门禁", "上下文构建器", "文风分析师", "节拍规划师",
            "伏笔推进器", "正文生成器", "审查员", "定向修正器",
            "状态同步器", "升级节点",
            "__start__", "__end__",
        }
        assert expected.issubset(node_names)


# ============================================================================
# 节点级单元测试（mock LLM，不跑全图）
# ============================================================================


@pytest_asyncio.fixture
async def _seed_novel_for_nodes():
    """创建测试 Novel（导入亚文化包 + 创建 Novel）"""
    from subculture.services.import_service import import_from_folder
    import tempfile
    from pathlib import Path

    md_dir = Path(tempfile.mkdtemp(prefix="test_pkg_"))
    (md_dir / "01_physics.md").write_text("# 灵子衰减定律\n\n灵压每米衰减1%。\n", encoding="utf-8")
    (md_dir / "02_character.md").write_text("# 陆之一\n\n绝灵之体。\n", encoding="utf-8")
    (md_dir / "03_style.md").write_text("# 文风公约\n\n冷峻写实。\n", encoding="utf-8")
    (md_dir / "04_taboos.md").write_text("# 宪法规约\n\n禁止主角开挂。\n", encoding="utf-8")

    import time
    pkg = await import_from_folder(str(md_dir), name=f"test_chapter_{int(time.monotonic() * 1000)}", version="0.1")

    result = await create_novel_with_subculture(
        title="节点单元测试",
        package_id=pkg.id,
        novel_id="test-node-novel",
    )
    if not result.get("success"):
        pytest.skip(f"创建 Novel 失败: {result.get('error', 'unknown')}")
    return result["novel_id"], pkg.id


class TestDocGateNode:
    """Node 1: 文档门禁 — 纯 DB 查表，无 LLM"""

    @pytest.mark.asyncio
    async def test_gate_pass_with_taboos(self, _seed_novel_for_nodes):
        """有 taboos → 门禁通过"""
        from engine.graph.chapter_writing_nodes import doc_gate_node

        novel_id, pkg_id = _seed_novel_for_nodes
        state: WriterState = {
            "novel_id": novel_id, "subculture_package_id": pkg_id,
            "chapter_number": 1, "chapter_title": "测试", "scene_description": "场景",
            "characters_in_scene": ["陆之一"],
            "doc_gate_result": None, "context_layers": None,
            "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }

        result = await doc_gate_node(state)
        assert result["doc_gate_result"]["passed"] is True
        assert len(result["doc_gate_result"]["missing_items"]) == 0

    @pytest.mark.asyncio
    async def test_gate_fail_novel_not_found(self, temp_data_dir):
        """Novel 不存在 → 门禁拒绝"""
        from engine.graph.chapter_writing_nodes import doc_gate_node

        state: WriterState = {
            "novel_id": "nonexistent", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "", "scene_description": "",
            "characters_in_scene": [],
            "doc_gate_result": None, "context_layers": None,
            "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }
        result = await doc_gate_node(state)
        assert result["doc_gate_result"]["passed"] is False
        assert any("不存在" in m for m in result["doc_gate_result"]["missing_items"])


class TestContextNode:
    """Node 2: 上下文构建器 — 委托 build_context"""

    @pytest.mark.asyncio
    async def test_context_returns_layers(self, temp_data_dir, monkeypatch):
        """mock build_context → 返回四层（无需真实 package import）"""
        from engine.graph.chapter_writing_nodes import context_node

        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "", "scene_description": "工厂区",
            "characters_in_scene": ["陆之一"],
            "doc_gate_result": None, "context_layers": None,
            "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }

        import engine.graph.chapter_writing_nodes as nodes_mod
        monkeypatch.setattr(nodes_mod, "build_context", _fake_build_context)

        result = await context_node(state)
        assert result["context_layers"]["t0_hard"] == ["禁止主角开挂"]
        assert result["context_layers"]["t1_triggered"] == ["陆之一"]


class TestProseNode:
    """Node 6: 正文生成器 — mock LLM"""

    @pytest.mark.asyncio
    async def test_prose_generates_draft(self, monkeypatch):
        """mock chat → 返回正文"""
        from engine.graph.chapter_writing_nodes import prose_node

        fake_draft = "第一章正文内容，陆之一走在工厂区。"
        async def fake_chat(*args, **kwargs):
            return {"choices": [{"message": {"content": fake_draft}}]}

        import engine.graph.chapter_writing_nodes as nodes_mod
        monkeypatch.setattr(nodes_mod, "chat", fake_chat)

        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "开篇", "scene_description": "工厂区",
            "characters_in_scene": ["陆之一"],
            "doc_gate_result": None,
            "context_layers": {"t0_hard": [], "t1_triggered": [], "t2_categorical": [], "t3_dynamic": []},
            "beat_plan": {"beats": []},
            "foreshadows_to_push": [],
            "voice_profile": {"style": "写实", "tone": "紧张", "pov": "第三人称", "sentence_length": "短", "description_density": "中"},
            "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }

        result = await prose_node(state)
        assert "draft" in result
        assert len(result["draft"]) > 0


class TestReviewNode:
    """Node 7: 审查员 — mock 模式下按 revision_count 返回"""

    def _make_state(self, revision_count: int) -> WriterState:
        return {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "", "scene_description": "",
            "characters_in_scene": [],
            "doc_gate_result": None,
            "context_layers": {"t0_hard": [], "t1_triggered": [], "t2_categorical": [], "t3_dynamic": []},
            "beat_plan": None, "foreshadows_to_push": [],
            "voice_profile": None,
            "draft": "章稿内容...",
            "review_result": None,
            "revision_count": revision_count,
            "final_draft": None, "error": None,
        }

    @pytest.mark.asyncio
    async def test_review_mock_pass_early_rounds(self):
        """前 2 轮 → review passed"""
        from engine.graph.chapter_writing_nodes import review_node

        result = await review_node(self._make_state(0))
        assert result["review_result"]["passed"] is True

    @pytest.mark.asyncio
    async def test_review_mock_fail_late_rounds(self):
        """第 3+ 轮 → review failed"""
        from engine.graph.chapter_writing_nodes import review_node

        result = await review_node(self._make_state(3))
        assert result["review_result"]["passed"] is False
        assert len(result["review_result"]["failed_dimensions"]) > 0


class TestForeshadowPushNode:
    """Node 5: 伏笔推进器 — 纯 DB 查表"""

    @pytest.mark.asyncio
    async def test_no_foreshadows_returns_empty(self, _seed_novel_for_nodes):
        """无伏笔 → 空列表"""
        from engine.graph.chapter_writing_nodes import foreshadow_push_node

        novel_id, pkg_id = _seed_novel_for_nodes
        state: WriterState = {
            "novel_id": novel_id, "subculture_package_id": pkg_id,
            "chapter_number": 1, "chapter_title": "", "scene_description": "",
            "characters_in_scene": [],
            "doc_gate_result": None, "context_layers": None,
            "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }
        result = await foreshadow_push_node(state)
        assert result["foreshadows_to_push"] == []


class TestEscalateNode:
    """Node 10: 升级节点"""

    @pytest.mark.asyncio
    async def test_escalate_sets_error(self):
        from engine.graph.chapter_writing_nodes import escalate_node

        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 3, "chapter_title": "", "scene_description": "",
            "characters_in_scene": [],
            "doc_gate_result": None, "context_layers": None,
            "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 5, "final_draft": None, "error": None,
        }
        result = await escalate_node(state)
        assert "error" in result
        assert "人工介入" in result["error"]
