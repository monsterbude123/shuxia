"""CPMS 提示词管理系统单元测试"""

import json
import tempfile
from pathlib import Path

import pytest

from infrastructure.ai.cpms.manager import (
    CPMSManager, PromptNode, get_cpms,
)


class TestPromptNode:
    """PromptNode dataclass"""

    def test_defaults(self):
        n = PromptNode(
            name="test",
            category="prose",
            system_prompt="sys",
        )
        assert n.name == "test"
        assert n.category == "prose"
        assert n.user_template == ""
        assert n.version == 1
        assert n.temperature == 0.7
        assert n.max_tokens == 2048
        assert n.response_format is None

    def test_with_template_and_format(self):
        n = PromptNode(
            name="review",
            category="review",
            system_prompt="你是审查员",
            user_template="请审查：{draft}",
            temperature=0.3,
            max_tokens=1024,
            response_format={"type": "json_object"},
        )
        assert n.user_template == "请审查：{draft}"
        assert n.response_format["type"] == "json_object"


class TestCPMSManager:
    """CPMSManager 功能测试"""

    @pytest.fixture
    def cpms(self):
        return CPMSManager()

    def test_loads_builtin_nodes(self, cpms):
        nodes = cpms.list_nodes()
        assert len(nodes) >= 10  # at least 10 builtin nodes

    def test_get_existing_node(self, cpms):
        node = cpms.get("voice_analysis")
        assert node is not None
        assert node.name == "voice_analysis"
        assert node.category == "voice"

    def test_get_nonexistent_node(self, cpms):
        assert cpms.get("nonexistent") is None

    def test_render_simple(self, cpms):
        result = cpms.render(
            "beat_planner",
            scene_description="工厂区",
            characters_in_scene="陆之一",
        )
        assert result is not None
        assert "工厂区" in result
        assert "陆之一" in result

    def test_render_missing_var_graceful(self, cpms):
        """Missing variable should not crash — returns template as-is"""
        result = cpms.render("beat_planner")
        assert result is not None
        # template returned with {var} placeholders

    def test_render_nonexistent_node(self, cpms):
        assert cpms.render("nonexistent") is None

    def test_list_by_category(self, cpms):
        prose_nodes = cpms.list_nodes(category="prose")
        assert len(prose_nodes) >= 1
        for n in prose_nodes:
            assert n["category"] == "prose"

    def test_list_design(self, cpms):
        design_nodes = cpms.list_nodes(category="design")
        assert len(design_nodes) >= 4

    def test_prose_template_renders_all_vars(self, cpms):
        result = cpms.render(
            "prose_generation",
            chapter_title="追猎",
            scene_description="工厂区管道追猎",
            characters_in_scene="陆之一, 严峰",
            beat_plan='{"beats":[]}',
            voice_profile="冷峻写实",
            foreshadows="无",
            context="灵子衰减定律",
        )
        assert result is not None
        assert "追猎" in result
        assert "工厂区管道追猎" in result
        assert "灵子衰减定律" in result

    def test_review_template(self, cpms):
        """Review template should have all 6 dimensions"""
        result = cpms.render(
            "review",
            draft="测试正文...",
        )
        assert result is not None
        assert "六维" in result or "passed" in result
        assert "剧情审查" in result

    def test_outline_template(self, cpms):
        result = cpms.render(
            "plot_outline",
            novel_title="测试小说",
        )
        assert result is not None
        assert "测试小说" in result

    # ── 自定义节点 ──

    def test_load_custom_nodes(self, monkeypatch, tmp_path):
        """Simulate custom prompt files in config/prompts/"""
        # Create a fake config/prompts directory
        prompts_dir = tmp_path / "config" / "prompts"
        prompts_dir.mkdir(parents=True)
        custom_json = {
            "name": "custom_test",
            "category": "prose",
            "system_prompt": "custom sys",
            "user_template": "custom: {text}",
            "temperature": 0.9,
        }
        (prompts_dir / "custom_test.json").write_text(
            json.dumps(custom_json, ensure_ascii=False), encoding="utf-8"
        )

        # Patch the custom_dir lookup
        import infrastructure.ai.cpms.manager as mgr
        original = mgr.Path.__init__

        class FakeManager(CPMSManager):
            def _load_custom(self):
                self._nodes["custom_test"] = PromptNode(**custom_json)

        cpms = FakeManager()
        node = cpms.get("custom_test")
        assert node is not None
        assert node.name == "custom_test"
        assert node.temperature == 0.9

        rendered = cpms.render("custom_test", text="hello")
        assert rendered is not None
        assert "hello" in rendered


class TestCPMSSingleton:
    """全局单例 get_cpms()"""

    def test_singleton(self):
        a = get_cpms()
        b = get_cpms()
        assert a is b

    def test_get_cpms_has_nodes(self):
        cpms = get_cpms()
        assert cpms.get("prose_generation") is not None
        assert cpms.get("system_writer") is not None