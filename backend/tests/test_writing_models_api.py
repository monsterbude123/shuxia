"""模型配置 API 测试 — W05 后端 (L4-265)

测试 settings.py 中补全的 3 个模型配置端点：
- GET  /api/settings/models        — 列出全部模型 + 配置状态
- POST /api/settings/models/test   — 测试 API Key 有效性
- PUT  /api/settings/models/{id}   — 更新 API Key/默认状态

需要 temp_data_dir + client fixture (httpx.AsyncClient)。
"""

import pytest


# ═══════════════════════════════════════════
# GET /api/settings/models
# ═══════════════════════════════════════════

@pytest.mark.asyncio
class TestListModels:
    async def test_list_models_returns_all(self, client):
        """列出全部模型（应返回预定义的 5 个模型）"""
        res = await client.get("/api/settings/models")
        assert res.status_code == 200
        data = res.json()
        assert "models" in data
        assert isinstance(data["models"], list)
        assert len(data["models"]) >= 1
        # 每个模型应有 id, name, provider, is_default 字段
        for m in data["models"]:
            assert "id" in m
            assert "name" in m
            assert "provider" in m
            assert "is_default" in m

    async def test_list_models_has_api_key_field(self, client):
        """返回的模型应有 has_api_key 布尔字段（不暴露敏感信息）"""
        res = await client.get("/api/settings/models")
        assert res.status_code == 200
        data = res.json()
        for m in data["models"]:
            assert "has_api_key" in m
            assert isinstance(m["has_api_key"], bool)


# ═══════════════════════════════════════════
# POST /api/settings/models/test
# ═══════════════════════════════════════════

@pytest.mark.asyncio
class TestTestModelConnection:
    async def test_test_connection_missing_key(self, client):
        """未提供 api_key 时返回失败"""
        res = await client.post("/api/settings/models/test", json={
            "model_id": "gpt-4o",
        })
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is False

    async def test_test_connection_unknown_model(self, client):
        """测试未知 model_id 时返回错误"""
        res = await client.post("/api/settings/models/test", json={
            "model_id": "unknown-model-xyz",
            "api_key": "sk-test12345",
        })
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is False

    async def test_test_connection_with_key(self, client):
        """提供 api_key 时尝试连接（Mock LLM 环境下会失败但不应崩溃）"""
        res = await client.post("/api/settings/models/test", json={
            "model_id": "gpt-4o",
            "api_key": "sk-test-key-12345678",
        })
        assert res.status_code == 200
        data = res.json()
        assert "success" in data
        assert "message" in data


# ═══════════════════════════════════════════
# PUT /api/settings/models/{id}
# ═══════════════════════════════════════════

@pytest.mark.asyncio
class TestUpdateModel:
    async def test_update_api_key(self, client):
        """更新模型 API Key"""
        res = await client.put("/api/settings/models/gpt-4o", json={
            "api_key": "sk-new-test-key",
        })
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True

        # 验证回读
        res2 = await client.get("/api/settings/models")
        models = res2.json()["models"]
        gpt4 = [m for m in models if m["id"] == "gpt-4o"][0]
        assert gpt4["has_api_key"] is True

    async def test_update_set_default(self, client):
        """设置某个模型为默认模型"""
        res = await client.put("/api/settings/models/gpt-4o", json={
            "is_default": True,
        })
        assert res.status_code == 200
        assert res.json()["success"] is True

        # 验证回读：gpt-4o 应为默认
        res2 = await client.get("/api/settings/models")
        models = res2.json()["models"]
        gpt4 = [m for m in models if m["id"] == "gpt-4o"][0]
        assert gpt4["is_default"] is True

    async def test_update_set_default_exclusive(self, client):
        """设为默认后，其他模型不再是默认"""
        # 先设 gpt-4o 为默认
        await client.put("/api/settings/models/gpt-4o", json={"is_default": True})
        # 再设 claude-3.5-sonnet 为默认
        await client.put("/api/settings/models/claude-3.5-sonnet", json={"is_default": True})

        res = await client.get("/api/settings/models")
        models = res.json()["models"]
        gpt4 = [m for m in models if m["id"] == "gpt-4o"][0]
        claude = [m for m in models if m["id"] == "claude-3.5-sonnet"][0]
        assert gpt4["is_default"] is False
        assert claude["is_default"] is True

    async def test_update_unknown_model(self, client):
        """更新未知模型 ID 时返回 404"""
        res = await client.put("/api/settings/models/nonexistent-model-id", json={
            "api_key": "sk-test",
        })
        assert res.status_code == 404


# ═══════════════════════════════════════════
# Error Cases (spec.md L4-265: Scenario "API 加载失败")
# ═══════════════════════════════════════════

@pytest.mark.asyncio
class TestErrorCases:
    async def test_save_nonexistent_model(self, client):
        """保存不存在的模型 ID 返回 404"""
        res = await client.put("/api/settings/models/fake-model-999", json={
            "api_key": "sk-xxx",
        })
        assert res.status_code == 404
