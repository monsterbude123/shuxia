"""engine.context.builder 单元测试 — 四层上下文组装（T0/T1/T2/T3）

纯 mock 测试，不依赖 DB fixture。验证 builder 接口行为。
"""

import pytest


async def _empty_fetchall(*a, **kw):
    return []


async def _empty_fetchone(*a, **kw):
    return None


class TestBuildContextT0:
    """T0 层：硬约束（taboos + style_convention）"""

    @pytest.mark.asyncio
    async def test_t0_loads_taboos_and_style(self, monkeypatch):
        """T0 层应加载 Novel.taboos 列表 + style_convention"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {
                    "taboos": '["禁止主角开挂","灵气守恒"]',
                    "style_convention": '{"pov":"第三人称限知"}',
                }
            return None

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", _empty_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="",
        )

        assert "禁止主角开挂" in bundle["t0_hard"]
        assert "灵气守恒" in bundle["t0_hard"]
        # style_convention 非 "{}" 时应作为【文风公约】追加
        style_entries = [x for x in bundle["t0_hard"] if x.startswith("【文风公约】")]
        assert len(style_entries) == 1
        assert "第三人称限知" in style_entries[0]

    @pytest.mark.asyncio
    async def test_t0_handles_missing_novel(self, monkeypatch):
        """Novel 不存在时，T0 层应为空且不抛异常"""
        from engine.context import builder as b

        monkeypatch.setattr(b, "_db_fetchone", _empty_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", _empty_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="missing", package_id="p1", chapter_num=1,
            characters=[], scene_description="",
        )

        assert bundle["t0_hard"] == []

    @pytest.mark.asyncio
    async def test_t0_skips_empty_style(self, monkeypatch):
        """style_convention 为 "{}" 时不应追加到 T0"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", _empty_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="",
        )

        assert bundle["t0_hard"] == []


class TestBuildContextT1:
    """T1 层：触发角色（场景角色文档）"""

    @pytest.mark.asyncio
    async def test_t1_loads_character_docs(self, monkeypatch):
        """T1 层应按角色名匹配文档，按内容长度降序取 top3"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        async def mock_fetchall(sql, params=()):
            if "title LIKE" in sql:
                return [
                    {"title": "陆之一档案", "content": "绝灵之体，无法被灵场探测。"},
                ]
            return []

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=["陆之一"], scene_description="",
        )

        assert len(bundle["t1_triggered"]) == 1
        assert "陆之一档案" in bundle["t1_triggered"][0]
        assert "绝灵之体" in bundle["t1_triggered"][0]

    @pytest.mark.asyncio
    async def test_t1_empty_when_no_characters(self, monkeypatch):
        """无场景角色时，T1 层应为空"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", _empty_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="",
        )

        assert bundle["t1_triggered"] == []


class TestBuildContextT2:
    """T2 层：语义检索（ChromaDB 优先，降级分类查询）"""

    @pytest.mark.asyncio
    async def test_t2_uses_chroma_when_available(self, monkeypatch):
        """ChromaDB 返回结果时，T2 层应使用语义检索结果"""
        from engine.context import builder as b

        chroma_results = [
            {"file": "01_physics.md", "score": 0.15},
        ]

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            if "file = ?" in sql:
                return {"title": "灵子衰减定律", "content": "灵子不可凭空产生，总灵压持续降低。"}
            return None

        async def mock_fetchall(sql, params=()):
            return []

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: chroma_results)

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="工厂区管道追猎，灵压异常",
        )

        assert len(bundle["t2_categorical"]) > 0
        t2_text = "".join(bundle["t2_categorical"])
        assert "灵子不可" in t2_text
        assert "语义检索" in t2_text

    @pytest.mark.asyncio
    async def test_t2_fallback_to_category_query_when_chroma_empty(self, monkeypatch):
        """ChromaDB 返回空时，T2 层应降级到分类查询"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        async def mock_fetchall(sql, params=()):
            if "category = ?" in sql:
                return [{"title": "物理法则", "content": "灵压每米衰减1%。"}]
            return []

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="工厂区管道追猎",
        )

        assert len(bundle["t2_categorical"]) > 0
        assert "灵压" in bundle["t2_categorical"][0]

    @pytest.mark.asyncio
    async def test_t2_fallback_when_chroma_raises(self, monkeypatch):
        """ChromaDB 抛异常时，T2 层应降级到分类查询且不传播异常"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        async def mock_fetchall(sql, params=()):
            if "category = ?" in sql:
                return [{"title": "地理", "content": "玄黄界九洲。"}]
            return []

        def boom(*a, **kw):
            raise RuntimeError("chroma down")

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", boom)

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="工厂区",
        )

        assert len(bundle["t2_categorical"]) > 0
        assert "玄黄界" in bundle["t2_categorical"][0]

    @pytest.mark.asyncio
    async def test_t2_skips_chroma_when_no_scene_description(self, monkeypatch):
        """scene_description 为空时，T2 层不走 ChromaDB，直接降级分类查询"""
        from engine.context import builder as b

        chroma_called = {"n": 0}

        def chroma_search(*a, **kw):
            chroma_called["n"] += 1
            return []

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        async def mock_fetchall(sql, params=()):
            if "category = ?" in sql:
                return [{"title": "物理", "content": "灵压。"}]
            return []

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", chroma_search)

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="",
        )

        assert chroma_called["n"] == 0
        assert len(bundle["t2_categorical"]) > 0


class TestBuildContextT3:
    """T3 层：伏笔（本章 trigger/resolved）"""

    @pytest.mark.asyncio
    async def test_t3_loads_foreshadows(self, monkeypatch):
        """T3 层应加载本章 trigger/resolved 的伏笔"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        async def mock_fetchall(sql, params=()):
            if "foreshadows" in sql:
                return [
                    {"description": "陆之一的绝灵之体将在本章暴露"},
                    {"description": "严峰的灵识追踪失败"},
                ]
            return []

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=5,
            characters=[], scene_description="",
        )

        assert len(bundle["t3_dynamic"]) == 2
        assert "绝灵之体" in bundle["t3_dynamic"][0]
        assert "本章伏笔" in bundle["t3_dynamic"][0]

    @pytest.mark.asyncio
    async def test_t3_empty_when_no_foreshadows(self, monkeypatch):
        """本章无伏笔时，T3 层应为空"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": "[]", "style_convention": "{}"}
            return None

        async def mock_fetchall(sql, params=()):
            if "foreshadows" in sql:
                return []
            return []

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=99,
            characters=[], scene_description="",
        )

        assert bundle["t3_dynamic"] == []


class TestBuildContextContract:
    """build_context 接口契约测试"""

    @pytest.mark.asyncio
    async def test_returns_all_four_layers(self, monkeypatch):
        """返回的 ContextBundle 必须包含全部四层键"""
        from engine.context import builder as b

        async def mock_fetchone(sql, params=()):
            if "taboos" in sql:
                return {"taboos": '["禁挂"]', "style_convention": "{}"}
            return None

        async def mock_fetchall(sql, params=()):
            if "foreshadows" in sql:
                return [{"description": "伏笔A"}]
            return []

        monkeypatch.setattr(b, "_db_fetchone", mock_fetchone)
        monkeypatch.setattr(b, "_db_fetchall", mock_fetchall)
        monkeypatch.setattr(b, "chroma_search", lambda *a, **kw: [])

        bundle = await b.build_context(
            novel_id="n1", package_id="p1", chapter_num=1,
            characters=[], scene_description="",
        )

        assert set(bundle.keys()) == {"t0_hard", "t1_triggered", "t2_categorical", "t3_dynamic"}
        # 所有层都是 list[str]
        for key, val in bundle.items():
            assert isinstance(val, list), f"{key} 应为 list"
            for item in val:
                assert isinstance(item, str), f"{key} 的元素应为 str"

    @pytest.mark.asyncio
    async def test_context_node_delegates_to_builder(self, monkeypatch):
        """context_node 应委托给 build_context，输出格式保持 context_layers 不变"""
        from engine.graph import chapter_writing_nodes as cwn
        from engine.graph.states import WriterState

        captured: dict = {}

        async def fake_build_context(**kwargs):
            captured.update(kwargs)
            return {
                "t0_hard": ["禁挂"],
                "t1_triggered": [],
                "t2_categorical": [],
                "t3_dynamic": [],
            }

        monkeypatch.setattr(cwn, "build_context", fake_build_context)

        state: WriterState = {
            "novel_id": "n1", "subculture_package_id": "p1",
            "chapter_number": 7, "chapter_title": "t",
            "scene_description": "工厂区追猎",
            "characters_in_scene": ["陆之一"], "doc_gate_result": None,
            "context_layers": None, "beat_plan": None, "foreshadows_to_push": None,
            "voice_profile": None, "draft": None, "review_result": None,
            "revision_count": 0, "final_draft": None, "error": None,
        }

        result = await cwn.context_node(state)

        # 委托参数正确
        assert captured["novel_id"] == "n1"
        assert captured["package_id"] == "p1"
        assert captured["chapter_num"] == 7
        assert captured["characters"] == ["陆之一"]
        assert captured["scene_description"] == "工厂区追猎"
        # 输出格式保持不变
        assert result == {"context_layers": {
            "t0_hard": ["禁挂"],
            "t1_triggered": [],
            "t2_categorical": [],
            "t3_dynamic": [],
        }}

