"""BE-INFRA-05 / 06 / 07 集成测试

- BE-INFRA-05: GET /api/settings/index/status — 真实 ChromaDB 覆盖率
- BE-INFRA-06: GET /api/writing/{novelId}/suggestions — 真实规则分析
- BE-INFRA-07: POST /api/v1/settings/agents/{id}/test — 接真实 LLM Client
"""

import json


# ============================================================================
# BE-INFRA-05: index/status — 真实覆盖率
# ============================================================================

class TestIndexStatusAPI:
    """GET /api/settings/index/status 返回真实 ChromaDB 覆盖率"""

    async def test_empty_db_returns_zero(self, client):
        """空库 → total=0, indexed=0, coverage=0"""
        resp = await client.get("/api/settings/index/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_documents"] == 0
        assert data["indexed_documents"] == 0
        assert data["coverage"] == 0.0

    async def test_returns_real_document_count(self, client, sample_zip_data):
        """导入包后 → total_documents 反映 documents 表真实条数（非 mock 的 42）"""
        from subculture.services.import_service import import_from_zip
        await import_from_zip(sample_zip_data)
        # sample_zip_data 含 4 份文档
        resp = await client.get("/api/settings/index/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_documents"] == 4
        # chroma add_documents 被 conftest 屏蔽 → indexed=0
        assert data["indexed_documents"] == 0
        assert data["coverage"] == 0.0

    async def test_coverage_reflects_chroma_counts(self, client, sample_zip_data, monkeypatch):
        """monkeypatch chroma 计数 → coverage 真实反映比例"""
        from subculture.services.import_service import import_from_zip
        pkg = await import_from_zip(sample_zip_data)

        import subculture.services.chroma_store as chroma
        def fake_counts():
            return {pkg.id: 2}
        monkeypatch.setattr(chroma, "get_all_collection_counts", fake_counts)

        resp = await client.get("/api/settings/index/status")
        data = resp.json()
        assert data["total_documents"] == 4
        assert data["indexed_documents"] == 2
        assert data["coverage"] == 0.5


# ============================================================================
# BE-INFRA-06: suggestions — 真实规则分析
# ============================================================================

async def _seed_novel_with_data(client, temp_data_dir):
    """创建带章节/伏笔/角色的测试 Novel，返回 novel_id"""
    from database import get_db
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        # 插入包（外键依赖）
        await db.execute(
            "INSERT INTO packages (id, name, version, slug, storage_path, import_time) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            ("pkg-test", "测试包", "1.0", "test-pkg-sugg", "/tmp", now),
        )
        # 插入 Novel，含角色
        await db.execute(
            "INSERT INTO novels (id, title, subculture_package_id, characters, foreshadows, "
            "taboos, style_convention, world_info, review_rules, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "novel-sugg", "建议测试小说", "pkg-test",
                json.dumps([{"name": "叶辰", "description": "主角"}, {"name": "苏灵", "description": "女主"}]),
                "[]", "[]", "{}", "{}", "[]", now, now,
            ),
        )
        # 插入 8 章：叶辰只在第 1 章出场，后面 7 章未出场（>5 触发建议）
        for n in range(1, 9):
            chars = json.dumps(["叶辰"]) if n == 1 else json.dumps(["苏灵"])
            await db.execute(
                "INSERT INTO chapters (id, novel_id, number, title, characters_in_scene, "
                "status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (f"ch-{n}", "novel-sugg", n, f"第{n}章", chars, "completed", now, now),
            )
        # 插入未回收伏笔：第 1 章布设，当前第 8 章，已 7 章未回收
        await db.execute(
            "INSERT INTO foreshadows (id, novel_id, description, planted_chapter, "
            "trigger_chapter, resolved_chapter, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("fs-1", "novel-sugg", "神秘玉佩", 1, None, None, "planted", now),
        )
        # 插入章节草稿（含高频词 "冷笑"）
        for n in range(1, 9):
            content = "冷笑 冷笑 冷笑 冷笑 冷笑 冷笑" if n == 1 else "正文内容"
            await db.execute(
                "INSERT INTO chapter_drafts (id, chapter_id, version, content, word_count, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (f"draft-{n}", f"ch-{n}", 1, content, len(content), now),
            )
        await db.commit()
    return "novel-sugg"


class TestSuggestionsAPI:
    """GET /api/writing/{novelId}/suggestions 真实规则分析"""

    async def test_not_found(self, client):
        """Novel 不存在 → 404"""
        resp = await client.get("/api/writing/nonexistent/suggestions")
        assert resp.status_code == 404

    async def test_returns_real_foreshadow_stale(self, client, temp_data_dir):
        """伏笔未回收建议来自真实 foreshadows 表（非 mock 的 #7）"""
        novel_id = await _seed_novel_with_data(client, temp_data_dir)
        resp = await client.get(f"/api/writing/{novel_id}/suggestions")
        assert resp.status_code == 200
        data = resp.json()
        suggestions = data["suggestions"]
        stale = [s for s in suggestions if s["type"] == "foreshadow_stale"]
        assert len(stale) >= 1
        # 真实数据：fs-1，神秘玉佩，第1章布设
        assert stale[0]["foreshadow_id"] == "fs-1"
        assert "神秘玉佩" in stale[0]["message"]

    async def test_returns_real_character_absent(self, client, temp_data_dir):
        """角色长期未出场建议来自真实章节扫描（非 mock 的 '叶辰'）"""
        novel_id = await _seed_novel_with_data(client, temp_data_dir)
        resp = await client.get(f"/api/writing/{novel_id}/suggestions")
        data = resp.json()
        absent = [s for s in data["suggestions"] if s["type"] == "character_absent"]
        assert len(absent) >= 1
        names = [s["character_name"] for s in absent]
        assert "叶辰" in names  # 第1章后未出场，连续 7 章

    async def test_returns_real_word_frequency(self, client, temp_data_dir):
        """词频异常建议来自真实草稿统计（非 mock 的 87 次）"""
        novel_id = await _seed_novel_with_data(client, temp_data_dir)
        resp = await client.get(f"/api/writing/{novel_id}/suggestions")
        data = resp.json()
        wf = [s for s in data["suggestions"] if s["type"] == "word_frequency"]
        assert len(wf) >= 1
        words = [s["word"] for s in wf]
        assert "冷笑" in words


# ============================================================================
# BE-INFRA-07: agents/{id}/test — 接真实 LLM Client
# ============================================================================

class TestAgentTestAPI:
    """POST /api/v1/settings/agents/{id}/test 接 infrastructure.ai.llm_client.chat"""

    async def test_test_not_found(self, client):
        """Agent 不存在 → 404"""
        resp = await client.post(
            "/api/v1/settings/agents/nonexistent/test",
            json={"instruction": "你好"},
        )
        assert resp.status_code == 404

    async def test_test_calls_llm_client_chat(self, client, temp_data_dir, monkeypatch):
        """🔴RED: /test 应调用 llm_client.chat 并返回其响应（非硬编码字符串）"""
        from database import get_db
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat()
        async with get_db() as db:
            await db.execute(
                "INSERT INTO agents (id, name, persona, context_config, default_model, is_system, "
                "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("agent-test-1", "测试Agent", "你是测试员", "{}", "deepseek-v3", 0, now, now),
            )
            await db.commit()

        # 注入 fake chat — 证明 /test 走 llm_client.chat 而非硬编码
        fake_content = "【真实 LLM 响应】测试员已就位。"
        captured = {}

        async def fake_chat(system_prompt, user_message, **kwargs):
            captured["system_prompt"] = system_prompt
            captured["user_message"] = user_message
            captured["model"] = kwargs.get("model")
            return {"choices": [{"message": {"content": fake_content}}]}

        import infrastructure.ai.llm_client as llm_mod
        monkeypatch.setattr(llm_mod, "chat", fake_chat)

        resp = await client.post(
            "/api/v1/settings/agents/agent-test-1/test",
            json={"instruction": "介绍一下你自己"},
        )
        assert resp.status_code == 200
        data = resp.json()
        # 响应内容来自 fake_chat（证明走了 llm_client.chat）
        assert data["response"] == fake_content
        assert data["agent_id"] == "agent-test-1"
        assert data["agent_name"] == "测试Agent"
        # persona 作为 system_prompt 传入
        assert captured["system_prompt"] == "你是测试员"
        assert captured["user_message"] == "介绍一下你自己"

    async def test_test_default_instruction(self, client, temp_data_dir, monkeypatch):
        """不传 instruction → 使用默认值"""
        from database import get_db
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat()
        async with get_db() as db:
            await db.execute(
                "INSERT INTO agents (id, name, persona, context_config, default_model, is_system, "
                "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("agent-test-2", "默认测试", "你是助手", "{}", "deepseek-v3", 0, now, now),
            )
            await db.commit()

        async def fake_chat(system_prompt, user_message, **kwargs):
            return {"choices": [{"message": {"content": "ok"}}]}

        import infrastructure.ai.llm_client as llm_mod
        monkeypatch.setattr(llm_mod, "chat", fake_chat)

        resp = await client.post("/api/v1/settings/agents/agent-test-2/test")
        assert resp.status_code == 200
        data = resp.json()
        assert data["instruction"]  # 非空默认值
