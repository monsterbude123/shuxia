"""Pytest fixtures for ShuXia backend tests."""
import asyncio
import os
import shutil
import tempfile
import time
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# 保存原始 create_checkpointer（在 autouse _test_env mock 之前）
from engine.graph.checkpoint import create_checkpointer as _orig_create_checkpointer


# ============================================================================
# 轻量 autouse fixture — 关闭 embedding/ChromaDB，不初始化 DB
# ============================================================================

@pytest.fixture(autouse=True)
def _test_env(monkeypatch):
    """每个测试都需要的安全配置。不建临时目录、不初始化 DB。"""
    # 关闭真实 embedding API
    monkeypatch.setenv("SHUXIA_EMBEDDING_URL", "http://localhost:0/v1")
    import subculture.services.embedding_service as emb
    monkeypatch.setattr(emb, "EMBEDDING_BASE_URL", "http://localhost:0/v1")
    monkeypatch.setattr(emb, "_client", None)
    monkeypatch.setattr(emb, "_available", False)
    monkeypatch.setattr(emb, "_available_checked_at", time.time())

    # 屏蔽 ChromaDB 真实调用
    import subculture.services.chroma_store as chroma
    monkeypatch.setattr(chroma, "add_documents", lambda *a, **kw: None)
    monkeypatch.setattr(chroma, "search", lambda *a, **kw: [])
    monkeypatch.setattr(chroma, "delete_package", lambda *a, **kw: None)

    # 下游模块 from X import Y 引用同步 patch
    import subculture.services.document_service as doc_svc
    import subculture.services.import_service as imp_svc
    import subculture.services.package_service as pkg_svc
    import engine.context.builder as ctx_builder
    monkeypatch.setattr(doc_svc, "chroma_search", lambda *a, **kw: [])
    monkeypatch.setattr(imp_svc, "add_documents", lambda *a, **kw: None)
    monkeypatch.setattr(pkg_svc, "chroma_delete", lambda *a, **kw: None)
    monkeypatch.setattr(ctx_builder, "chroma_search", lambda *a, **kw: [])

    # LLM Provider 控制：默认 Mock 模式，环境变量 SHUXIA_TEST_REAL_LLM=1 开启真实 LLM
    if os.environ.get("SHUXIA_TEST_REAL_LLM") != "1":
        monkeypatch.setenv("LLM_API_KEY", "")
        monkeypatch.setenv("OPENAI_API_KEY", "")
        import infrastructure.ai.providers.provider_factory as pf
        pf._factory = None

    # Checkpointer 降级为 InMemorySaver
    from langgraph.checkpoint.memory import InMemorySaver
    import engine.graph.checkpoint as cp_mod
    import engine.graph.chapter_writing_graph as cwg
    import engine.graph.plot_design_graph as pdg
    import engine.graph as eg

    async def _mock_create_checkpointer(*a, **kw):
        return InMemorySaver()

    monkeypatch.setattr(cp_mod, "create_checkpointer", _mock_create_checkpointer)
    monkeypatch.setattr(cwg, "create_checkpointer", _mock_create_checkpointer)
    monkeypatch.setattr(pdg, "create_checkpointer", _mock_create_checkpointer)
    monkeypatch.setattr(eg, "create_checkpointer", _mock_create_checkpointer)


# ============================================================================
# 重量 fixture — 每个需要 DB 的测试独立临时目录
# ============================================================================

@pytest.fixture
def temp_data_dir(monkeypatch):
    """需要 DB 的测试显式声明。创建独立临时目录 + 初始化数据库。"""
    tmp = tempfile.mkdtemp(prefix="shuxia_test_")
    monkeypatch.setenv("SHUXIA_DATA_DIR", tmp)

    # 恢复真实 create_checkpointer（SHUXIA_DATA_DIR 已指向 temp dir，实现隔离）
    import engine.graph.checkpoint as cp_mod
    import engine.graph.chapter_writing_graph as cwg
    import engine.graph.plot_design_graph as pdg
    import engine.graph as eg
    monkeypatch.setattr(cp_mod, "create_checkpointer", _orig_create_checkpointer)
    monkeypatch.setattr(cwg, "create_checkpointer", _orig_create_checkpointer)
    monkeypatch.setattr(pdg, "create_checkpointer", _orig_create_checkpointer)
    monkeypatch.setattr(eg, "create_checkpointer", _orig_create_checkpointer)

    # database 模块常量
    import database
    monkeypatch.setattr(database, "DATA_DIR", Path(tmp))
    monkeypatch.setattr(database, "DB_PATH", Path(tmp) / "shuxia.db")
    monkeypatch.setattr(database, "PACKAGES_DIR", Path(tmp) / "packages")

    # 下游模块的 DB_PATH / PACKAGES_DIR 同步
    _monkeypatch_module_paths(monkeypatch, tmp)

    # 初始化数据库
    asyncio.run(database.init_db())

    yield tmp

    # 重置全局单例
    import engine.graph.supervisor as sup
    sup._supervisor = None
    import infrastructure.ai.providers.provider_factory as pf
    pf._factory = None

    shutil.rmtree(tmp, ignore_errors=True)


def _monkeypatch_module_paths(monkeypatch, tmp):
    """monkeypatch 所有持有 DB_PATH/DATA_DIR/PACKAGES_DIR 的模块"""
    tmp_path = Path(tmp)
    db_path = tmp_path / "shuxia.db"
    pkgs_dir = tmp_path / "packages"

    import subculture.services.package_service as pkg_svc
    import subculture.services.import_service as imp_svc
    import subculture.services.graph_service as grf_svc
    import subculture.services.validation_service as val_svc
    import subculture.services.export_service as exp_svc
    import subculture.services.document_service as doc_svc
    import engine.graph.subculture_importer as si_mod
    import subculture.routers.packages as r_packages
    import subculture.routers.dimensions as r_dimensions
    import interfaces.api.v1.subculture as r_subculture_library

    for svc in [pkg_svc, imp_svc, grf_svc, val_svc, exp_svc, doc_svc,
                si_mod, r_packages, r_dimensions, r_subculture_library]:
        # DB_PATH no longer needed — get_db() reads from database.DB_PATH (patched above)
        if hasattr(svc, "PACKAGES_DIR"):
            monkeypatch.setattr(svc, "PACKAGES_DIR", pkgs_dir)
        if hasattr(svc, "DATA_DIR"):
            monkeypatch.setattr(svc, "DATA_DIR", tmp_path)

    # DB_PATH is no longer re-exported by these modules — get_db() handles DB connections
    import engine.graph.chapter_writing_nodes as cwn
    import engine.context.builder as ctx_builder
    import engine.file_tree_service as fts
    import interfaces.api.v1.agents as agents_mod
    import interfaces.api.v1.settings as settings_mod

    import subculture.services.chroma_store as chroma
    monkeypatch.setattr(chroma, "DATA_DIR", tmp_path)
    monkeypatch.setattr(chroma, "_chroma_path", tmp_path / "chroma_db")
    monkeypatch.setattr(chroma, "_client", None)


# ============================================================================
# 辅助 fixtures
# ============================================================================

@pytest.fixture(scope="session")
def sample_zip_data():
    """提供含 4 份文档的测试 ZIP 包（bytestring 格式）

    文档列表：
    - physics_decl.md — 基础物理规则 (category: physics, title 含 "基础")
    - culture_history.md — 文明历史 (category: culture, 含废弃词"系统""数据库")
    - geography_decl.md — 地理声明 (category: geography, 引用 [physics_decl.md])
    - society_overview.md — 社会总览 (category: society, load_triggers 含 "势力",title 含 "势力")
    """
    import io
    import zipfile
    import yaml

    manifest = {
        "meta": {
            "name": "玄黄界基础设定",
            "version": "1.0.0",
            "author": "Test Author",
            "description": "玄黄界基础世界观设定",
            "compatible_genres": ["xianxia"],
            "created_at": "2025-01-01",
        },
        "docs": {
            "categories": [
                {"key": "physics", "label": "基础物理"},
                {"key": "culture", "label": "文明文化"},
                {"key": "geography", "label": "地理"},
                {"key": "faction", "label": "势力"},
            ],
            "entries": [
                {
                    "file": "physics_decl.md",
                    "title": "基础物理规则",
                    "category": "physics",
                    "description": "灵气基本规则",
                    "load_triggers": ["灵气", "规则", "修炼"],
                },
                {
                    "file": "culture_history.md",
                    "title": "文明兴衰史",
                    "category": "culture",
                    "description": "玄黄界文明变迁",
                    "load_triggers": ["历史", "文明"],
                },
                {
                    "file": "geography_decl.md",
                    "title": "地理概况",
                    "category": "geography",
                    "description": "玄黄界地理分布",
                    "load_triggers": ["地理", "大陆"],
                },
                {
                    "file": "society_overview.md",
                    "title": "势力格局总览",
                    "category": "faction",
                    "description": "玄黄界势力分布",
                    "load_triggers": ["势力", "宗门", "家族"],
                },
            ],
            "query_chains": [],
        },
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.yaml", yaml.dump(manifest, allow_unicode=True, default_flow_style=False))
        zf.writestr(
            "docs/physics_decl.md",
            "# 基础物理规则\n\n灵气密度随海拔变化，核心规则：\n- 灵气自上而下流动\n- 密度与修炼效率正相关\n",
        )
        zf.writestr(
            "docs/culture_history.md",
            "# 文明兴衰史\n\n调用系统中的数据库查询，发现文明迭代周期约三千年。\n远古宗门系统已失传。\n",
        )
        zf.writestr(
            "docs/geography_decl.md",
            "# 地理概况\n\n详见 [physics_decl.md](physics_decl.md) 中的灵气分布规则。\n"
            "玄黄界共九州，中州为尊。\n",
        )
        zf.writestr(
            "docs/society_overview.md",
            "# 势力格局总览\n\n三大宗门鼎立：青云宗、天剑宗、万妖谷。\n各宗门下辖若干家族势力。\n",
        )
    return buf.getvalue()


@pytest_asyncio.fixture
async def client(temp_data_dir):
    """创建 ASGI 测试客户端"""
    from main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
