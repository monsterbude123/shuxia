"""T2 层语义检索回归测试 — 通过 context_node 验证 builder 委托链路

验证 context_node 委托 build_context 后，T2 层语义检索行为保持不变。
纯 mock，不依赖 DB fixture。
"""

import pytest


class TestT2SemanticSearch:
    """T2 层语义检索 — context_node → builder 端到端委托回归"""

    @pytest.mark.asyncio
    async def test_context_node_t2_fallback_when_chroma_empty(self, monkeypatch):
        """ChromaDB 返回空时，T2 层应降级到分类查询"""
        from engine.context import builder as b
        from engine.graph import chapter_writing_nodes as cwn
        from engine.graph.states import WriterState

        async def mock_fetchall(sql, params=None):
            if "category = ?" in sql:
                return [{"title": "物理法则", "content": "灵压每米衰减1%。"}]
            return []

        async def mock_fetchone(sql, params=None):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            if "file = ?" in sql:
                return {"title": "物理法则", "content": "灵压每米衰减1%。"}
            return None

        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)

        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t",
            "scene_description": "工厂区管道追猎",
            "characters_in_scene": [], "doc_gate_result": None,
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }

        result = await cwn.context_node(state)
        layers = result["context_layers"]
        assert len(layers["t2_categorical"]) > 0
        assert "灵压" in layers["t2_categorical"][0]

    @pytest.mark.asyncio
    async def test_context_node_t2_uses_chroma_when_available(self, monkeypatch):
        """ChromaDB 返回结果时，T2 层应使用语义检索结果"""
        from engine.context import builder as b
        from engine.graph import chapter_writing_nodes as cwn
        from engine.graph.states import WriterState

        mock_chroma_results = [
            {"id": "01_physics.md", "file": "01_physics.md", "score": 0.15,
             "metadata": {"file": "01_physics.md"}},
        ]

        async def mock_fetchall(sql, params=None):
            return []

        async def mock_fetchone(sql, params=None):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            if "file = ?" in sql:
                return {"title": "灵子衰减定律", "content": "灵子不可凭空产生，总灵压持续降低。"}
            return None

        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: mock_chroma_results)

        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 1, "chapter_title": "t",
            "scene_description": "工厂区管道追猎，灵压异常",
            "characters_in_scene": [], "doc_gate_result": None,
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }

        result = await cwn.context_node(state)
        layers = result["context_layers"]
        assert len(layers["t2_categorical"]) > 0
        t2_text = "\n".join(layers["t2_categorical"])
        assert "灵子不可" in t2_text
        assert "语义检索" in t2_text
