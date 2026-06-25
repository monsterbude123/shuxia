"""测试后端服务层"""
import json
import pytest
from subculture.services.import_service import (
    import_from_zip, import_from_folder,
    preview_import_from_zip, preview_import_from_folder,
    _infer_category, _slugify,
)
from subculture.services.package_service import (
    list_packages, get_package, delete_package, update_package_meta,
)
from subculture.services.validation_service import validate_package, get_last_validation
from subculture.services.graph_service import build_dependency_graph
from subculture.services.export_service import export_package_zip

pytestmark = pytest.mark.usefixtures("temp_data_dir")


class TestSlugify:
    def test_basic(self):
        assert _slugify("玄黄界基础设定") == "玄黄界基础设定"

    def test_spaces_and_special(self):
        assert _slugify("Test Package v1.0!") == "test-package-v10"


class TestInferCategory:
    async def test_physics(self):
        cat = await _infer_category("physics.txt", "灵子衰减 灵场波动")
        assert cat == "physics"

    async def test_geography(self):
        cat = await _infer_category("map.txt", "玄黄界地图 大陆分布")
        assert cat == "geography"

    async def test_unknown(self):
        cat = await _infer_category("unknown.txt", "一些无关内容")
        assert cat == "meta"


class TestImportService:
    async def test_import_from_zip(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        assert pkg.name == "玄黄界基础设定"
        assert pkg.version == "1.0.0"
        assert pkg.entries_count == 4

    async def test_import_from_zip_no_manifest(self):
        import io, zipfile
        from exceptions import PackageImportError
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr("readme.txt", "hello")
        with pytest.raises(PackageImportError, match="manifest.yaml"):
            await import_from_zip(buffer.getvalue())

    async def test_import_zip_path_traversal(self):
        """路径穿越拒绝"""
        import io, zipfile
        from exceptions import PackageImportError
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr("manifest.yaml", "meta:\n  name: test\n  version: 1.0\n  description: test")
            zf.writestr("../../../etc/passwd", "malicious")
        with pytest.raises(PackageImportError, match="路径穿越"):
            await import_from_zip(buffer.getvalue())

    async def test_import_zip_too_many_files(self):
        """文件数超限拒绝"""
        import io, zipfile
        from exceptions import PackageImportError
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr("manifest.yaml", "meta:\n  name: test\n  version: 1.0\n  description: test")
            for i in range(5001):
                zf.writestr(f"doc_{i}.md", f"# Doc {i}")
        with pytest.raises(PackageImportError, match="超出"):
            await import_from_zip(buffer.getvalue())

    async def test_import_zip_nested(self):
        """嵌套 ZIP 拒绝"""
        import io, zipfile
        from exceptions import PackageImportError
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr("manifest.yaml", "meta:\n  name: test\n  version: 1.0\n  description: test")
            zf.writestr("inner.zip", "not a real zip")
        with pytest.raises(PackageImportError, match="嵌套"):
            await import_from_zip(buffer.getvalue())

    async def test_import_zip_bad_data(self):
        """损坏 ZIP 拒绝"""
        import io
        from exceptions import PackageImportError
        with pytest.raises(PackageImportError, match="已损坏"):
            await import_from_zip(b"not a zip file at all")

    async def test_preview_import_from_zip(self, sample_zip_data):
        preview = await preview_import_from_zip(sample_zip_data)
        assert preview["name"] == "玄黄界基础设定"
        assert preview["entries_count"] == 4
        assert not preview["is_duplicate"]

    async def test_import_from_folder(self, sample_md_files):
        pkg = await import_from_folder(sample_md_files, name="测试文件夹包")
        assert pkg.name == "测试文件夹包"
        assert pkg.entries_count == 3
        assert pkg.version == "0.1.0"

    async def test_preview_import_from_folder(self, sample_md_files):
        preview = await preview_import_from_folder(sample_md_files)
        assert preview["entries_count"] == 3

    async def test_import_from_folder_nonexistent(self):
        """不存在的路径：glob 返回空列表，可正常创建空包"""
        pkg = await import_from_folder("/nonexistent/path", name="空包")
        assert pkg.name == "空包"
        assert pkg.entries_count == 0


class TestPackageService:
    async def test_list_empty(self):
        packages = await list_packages()
        assert packages == []

    async def test_list_after_import(self, sample_zip_data):
        await import_from_zip(sample_zip_data)
        packages = await list_packages()
        assert len(packages) == 1
        assert packages[0].name == "玄黄界基础设定"

    async def test_list_search(self, sample_zip_data):
        await import_from_zip(sample_zip_data)
        packages = await list_packages(search="玄黄")
        assert len(packages) == 1
        packages = await list_packages(search="不存在")
        assert len(packages) == 0

    async def test_get_package(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        found = await get_package(pkg.id)
        assert found is not None
        assert found.name == pkg.name

    async def test_get_package_not_found(self):
        assert await get_package("nonexistent") is None

    async def test_delete_package(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        assert await delete_package(pkg.id)
        assert await get_package(pkg.id) is None

    async def test_delete_package_not_found(self):
        assert not await delete_package("nonexistent")

    async def test_update_package_meta(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        updated = await update_package_meta(pkg.id, name="新名称", author="新作者")
        assert updated.name == "新名称"
        assert updated.author == "新作者"


class TestValidationService:
    async def test_validate_package(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        report = await validate_package(pkg.id)
        assert report.package_id == pkg.id
        assert report.total_score > 0
        assert len(report.dimensions) == 5
        # 五维都存在
        for dim in ["core_rules", "geography", "society", "culture", "daily_life"]:
            assert dim in report.dimensions

    async def test_term_violations(self, sample_zip_data):
        """culture_history.md 包含 '系统' 和 '数据库' 两个废弃词"""
        pkg = await import_from_zip(sample_zip_data)
        report = await validate_package(pkg.id)
        # culture_history.md 内容: "调用系统中的数据库查询"
        violations = [v for v in report.term_violations]
        assert len(violations) > 0

    async def test_broken_refs(self, sample_zip_data):
        """geography_decl.md 引用了 physics_decl.md (存在) 和可能不存在的"""
        pkg = await import_from_zip(sample_zip_data)
        report = await validate_package(pkg.id)
        # physics_decl.md 应该存在，不应有断裂
        for ref in report.broken_refs:
            assert ref["missing_ref"] != "physics_decl.md"

    async def test_get_last_validation(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        report = await validate_package(pkg.id)
        last, ts = await get_last_validation(pkg.id)
        assert last is not None
        assert last["total_score"] == report.total_score

    async def test_validate_nonexistent_package(self):
        from exceptions import EntityNotFoundError
        with pytest.raises(EntityNotFoundError, match="不存在"):
            await validate_package("nonexistent")


class TestGraphService:
    async def test_build_graph(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        graph = await build_dependency_graph(pkg.id)
        assert len(graph.nodes) == 4
        assert len(graph.edges) >= 1  # geography 引用 physics

    async def test_graph_broken_edges(self, sample_zip_data):
        """测试断裂引用检测"""
        # 已有 ZIP 包含 geography→physics (有效)
        # 没有故意引入断裂引用，但 graph 会检查所有 md links
        pkg = await import_from_zip(sample_zip_data)
        graph = await build_dependency_graph(pkg.id)
        broken_edges = [e for e in graph.edges if e.get("broken")]
        # geography→physics 应该不断裂
        for e in graph.edges:
            if e["source"].endswith("geography") and "physics" in e.get("target", ""):
                assert not e["broken"]

    async def test_graph_nonexistent_package(self):
        from exceptions import EntityNotFoundError
        with pytest.raises(EntityNotFoundError, match="不存在"):
            await build_dependency_graph("nonexistent")


class TestExportService:
    async def test_export_zip(self, sample_zip_data):
        pkg = await import_from_zip(sample_zip_data)
        zip_data = await export_package_zip(pkg.id)
        assert zip_data is not None
        assert len(zip_data) > 0
        # 验证导出的 ZIP 包含 manifest.yaml
        import io, zipfile
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
            names = zf.namelist()
            assert "manifest.yaml" in names
            assert "README.md" in names
            assert any(n.startswith("docs/") for n in names)

    async def test_export_nonexistent_package(self):
        assert await export_package_zip("nonexistent") is None

    async def test_export_reimportable(self, sample_zip_data):
        """导出的包可以重新导入（先删除原包避免 UNIQUE 约束）"""
        from subculture.services.package_service import delete_package
        pkg = await import_from_zip(sample_zip_data)
        zip_data = await export_package_zip(pkg.id)
        # 删除原包，避免 (name, version) UNIQUE 冲突
        await delete_package(pkg.id)
        pkg2 = await import_from_zip(zip_data)
        assert pkg2.name == pkg.name
