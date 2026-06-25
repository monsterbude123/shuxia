"""Skills CRUD + Preview API 集成测试

覆盖 BE-INFRA-01 (CRUD /api/v1/settings/skills) + BE-INFRA-02 (preview)。
需要 temp_data_dir + client fixture。
"""

import pytest


@pytest.mark.asyncio
class TestSkillsList:
    """GET /api/v1/settings/skills"""

    async def test_list_empty(self, client):
        """空库时返回空列表"""
        res = await client.get("/api/v1/settings/skills")
        assert res.status_code == 200
        data = res.json()
        assert "skills" in data
        assert data["skills"] == []

    async def test_list_after_create(self, client):
        """创建后列表包含该 Skill"""
        await client.post("/api/v1/settings/skills", json={
            "name": "test-skill-1",
            "prompt_template": "Hello {{name}}",
        })
        res = await client.get("/api/v1/settings/skills")
        assert res.status_code == 200
        skills = res.json()["skills"]
        assert len(skills) >= 1
        assert any(s["name"] == "test-skill-1" for s in skills)


@pytest.mark.asyncio
class TestSkillsCreate:
    """POST /api/v1/settings/skills"""

    async def test_create_minimal(self, client):
        """最小字段创建"""
        res = await client.post("/api/v1/settings/skills", json={
            "name": "minimal-skill",
            "prompt_template": "写一段话",
        })
        assert res.status_code == 200
        skill = res.json()
        assert skill["id"]
        assert skill["name"] == "minimal-skill"
        assert skill["prompt_template"] == "写一段话"
        assert skill["enabled"] is True
        assert skill["is_system"] is False

    async def test_create_full_v2_fields(self, client):
        """完整 v2 字段：promptTemplate + variables + toolChain + contextSelector + postProcess + triggerConditions"""
        res = await client.post("/api/v1/settings/skills", json={
            "name": "full-v2-skill",
            "description": "完整 v2 Skill",
            "category": "writing",
            "prompt_template": "角色: {{character}}\n场景: {{scene}}\n请续写。",
            "variables": [
                {"name": "character", "type": "string", "required": True},
                {"name": "scene", "type": "string", "required": False},
            ],
            "tool_chain": [
                {"tool": "search_context", "args": {"query": "{{character}}"}},
            ],
            "context_selector": {
                "layers": ["T0", "T1"],
                "max_tokens": 4096,
            },
            "post_process": {
                "type": "trim",
                "max_length": 2000,
            },
            "trigger_conditions": [
                {"field": "chapter_type", "op": "eq", "value": "dialogue"},
            ],
            "enabled": True,
        })
        assert res.status_code == 200
        skill = res.json()
        assert skill["id"]
        assert skill["name"] == "full-v2-skill"
        assert skill["description"] == "完整 v2 Skill"
        assert skill["category"] == "writing"
        # JSON 字段应被反序列化为原生类型
        assert isinstance(skill["variables"], list)
        assert len(skill["variables"]) == 2
        assert skill["variables"][0]["name"] == "character"
        assert isinstance(skill["tool_chain"], list)
        assert skill["tool_chain"][0]["tool"] == "search_context"
        assert isinstance(skill["context_selector"], dict)
        assert skill["context_selector"]["layers"] == ["T0", "T1"]
        assert isinstance(skill["post_process"], dict)
        assert skill["post_process"]["type"] == "trim"
        assert isinstance(skill["trigger_conditions"], list)
        assert skill["trigger_conditions"][0]["field"] == "chapter_type"

    async def test_create_duplicate_name(self, client):
        """重名创建返回 400 + 统一错误结构"""
        await client.post("/api/v1/settings/skills", json={
            "name": "dup-skill",
            "prompt_template": "t1",
        })
        res = await client.post("/api/v1/settings/skills", json={
            "name": "dup-skill",
            "prompt_template": "t2",
        })
        assert res.status_code == 400
        body = res.json()
        # 统一错误响应结构 {success, message, code, details}
        assert body["success"] is False
        assert body["code"] == "BAD_REQUEST"
        assert "message" in body


@pytest.mark.asyncio
class TestSkillsUpdate:
    """PUT /api/v1/settings/skills/{skill_id}"""

    async def test_update_partial(self, client):
        """部分更新"""
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "update-target",
            "prompt_template": "原始模板",
        })
        skill_id = create_res.json()["id"]

        res = await client.put(f"/api/v1/settings/skills/{skill_id}", json={
            "description": "更新后的描述",
            "prompt_template": "新模板 {{topic}}",
        })
        assert res.status_code == 200
        skill = res.json()
        assert skill["description"] == "更新后的描述"
        assert skill["prompt_template"] == "新模板 {{topic}}"
        # 未更新的字段保持不变
        assert skill["name"] == "update-target"

    async def test_update_json_fields(self, client):
        """更新 JSON 字段"""
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "json-update-target",
            "prompt_template": "t",
        })
        skill_id = create_res.json()["id"]

        res = await client.put(f"/api/v1/settings/skills/{skill_id}", json={
            "variables": [{"name": "x", "type": "string"}],
            "context_selector": {"layers": ["T2"]},
        })
        assert res.status_code == 200
        skill = res.json()
        assert skill["variables"] == [{"name": "x", "type": "string"}]
        assert skill["context_selector"] == {"layers": ["T2"]}

    async def test_update_not_found(self, client):
        """更新不存在的 Skill 返回 404 + 统一错误结构"""
        res = await client.put("/api/v1/settings/skills/nonexistent-id", json={
            "name": "whatever",
        })
        assert res.status_code == 404
        body = res.json()
        assert body["success"] is False
        assert body["code"] == "NOT_FOUND"

    async def test_update_no_fields(self, client):
        """空更新返回 400"""
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "no-update",
            "prompt_template": "t",
        })
        skill_id = create_res.json()["id"]

        res = await client.put(f"/api/v1/settings/skills/{skill_id}", json={})
        assert res.status_code == 400


@pytest.mark.asyncio
class TestSkillsDelete:
    """DELETE /api/v1/settings/skills/{skill_id}"""

    async def test_delete_success(self, client):
        """删除后列表不再包含该 Skill"""
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "delete-me",
            "prompt_template": "t",
        })
        skill_id = create_res.json()["id"]

        res = await client.delete(f"/api/v1/settings/skills/{skill_id}")
        assert res.status_code == 200
        assert res.json()["deleted"] == skill_id

        # 确认已删除
        list_res = await client.get("/api/v1/settings/skills")
        assert all(s["id"] != skill_id for s in list_res.json()["skills"])

    async def test_delete_not_found(self, client):
        """删除不存在的 Skill 返回 404"""
        res = await client.delete("/api/v1/settings/skills/nonexistent-id")
        assert res.status_code == 404
        body = res.json()
        assert body["success"] is False
        assert body["code"] == "NOT_FOUND"


@pytest.mark.asyncio
class TestSkillsPreview:
    """POST /api/v1/settings/skills/{skill_id}/preview — BE-INFRA-02"""

    async def test_preview_variable_replacement(self, client):
        """变量替换：{{var}} → 实际值"""
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "preview-test",
            "prompt_template": "角色: {{character}}\n场景: {{scene}}\n请续写。",
        })
        skill_id = create_res.json()["id"]

        res = await client.post(
            f"/api/v1/settings/skills/{skill_id}/preview",
            json={"variables": {"character": "林动", "scene": "密林深处"}},
        )
        assert res.status_code == 200
        prompt = res.json()["prompt"]
        assert "林动" in prompt
        assert "密林深处" in prompt
        assert "{{character}}" not in prompt
        assert "{{scene}}" not in prompt

    async def test_preview_no_variables(self, client):
        """无变量时返回原始模板"""
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "preview-no-vars",
            "prompt_template": "没有变量的模板",
        })
        skill_id = create_res.json()["id"]

        res = await client.post(
            f"/api/v1/settings/skills/{skill_id}/preview",
            json={"variables": {}},
        )
        assert res.status_code == 200
        assert res.json()["prompt"] == "没有变量的模板"

    async def test_preview_partial_variables(self, client):
        """部分变量替换：未提供的变量保留 {{}}"""
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "preview-partial",
            "prompt_template": "{{a}} + {{b}} = ?",
        })
        skill_id = create_res.json()["id"]

        res = await client.post(
            f"/api/v1/settings/skills/{skill_id}/preview",
            json={"variables": {"a": "1"}},
        )
        assert res.status_code == 200
        prompt = res.json()["prompt"]
        assert "1" in prompt
        assert "{{b}}" in prompt  # 未提供的变量保留

    async def test_preview_not_found(self, client):
        """预览不存在的 Skill 返回 404"""
        res = await client.post(
            "/api/v1/settings/skills/nonexistent-id/preview",
            json={"variables": {}},
        )
        assert res.status_code == 404
        body = res.json()
        assert body["success"] is False
        assert body["code"] == "NOT_FOUND"

    async def test_preview_no_llm_call(self, client):
        """预览仅做变量替换，不调用 LLM（快速返回）"""
        import time
        create_res = await client.post("/api/v1/settings/skills", json={
            "name": "preview-fast",
            "prompt_template": "测试 {{x}}",
        })
        skill_id = create_res.json()["id"]

        start = time.monotonic()
        res = await client.post(
            f"/api/v1/settings/skills/{skill_id}/preview",
            json={"variables": {"x": "值"}},
        )
        elapsed = time.monotonic() - start
        assert res.status_code == 200
        # 变量替换应极快（< 2s），不涉及 LLM 调用
        assert elapsed < 2.0
